"""
Nexus Campus test server.
Serves the frontend AND tracks login events WITHOUT ever storing
usernames or passwords -- only that a login happened, when, and
a running count.

Run:  python server.py
Then open http://localhost:5500

login_log.txt contains lines like:
  2026-08-08T10:15:32 | ip=192.168.1.14 | login #7

Whatever username was typed IS sent back in the response so the
dashboard can show a personalized greeting -- but it is never
written to disk or printed here. Only the fact that a login
occurred is recorded.
"""
import http.server
import json
import datetime
import os
import re
import urllib.parse

# Render (and most hosts) assign a port via the PORT env var -- falls back
# to 5500 for local testing.
PORT = int(os.environ.get("PORT", 5500))
LOG_FILE = "login_log.txt"
COUNT_FILE = "login_count.txt"
PDF_DIR_NAME = "pdfs"
MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # 25MB cap on PDF uploads

# Set this via your host's environment variables dashboard instead of
# hardcoding it here -- especially once this code lives in a GitHub repo.
# Falls back to a default for local testing only.
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "nexus-admin-2026")


def parse_multipart(body: bytes, boundary: str):
    """Minimal multipart/form-data parser using only the standard library.
    Returns (fields: dict[str,str], file_part: (filename, bytes) | None)."""
    boundary_bytes = ("--" + boundary).encode()
    fields = {}
    file_part = None
    for raw_part in body.split(boundary_bytes):
        part = raw_part.strip(b"\r\n")
        if not part or part == b"--":
            continue
        if b"\r\n\r\n" not in part:
            continue
        header_bytes, content = part.split(b"\r\n\r\n", 1)
        content = content[:-2] if content.endswith(b"\r\n") else content
        headers = header_bytes.decode(errors="replace")
        # NOTE: match name="..." that is NOT preceded by "file" (i.e. not part
        # of filename="..."), since "filename" contains "name" as a substring
        # and a naive combined regex mismatches on that.
        name_match = re.search(r'(?<!file)name="([^"]*)"', headers, re.IGNORECASE)
        filename_match = re.search(r'filename="([^"]*)"', headers, re.IGNORECASE)
        if not name_match:
            continue
        field_name = name_match.group(1)
        filename = filename_match.group(1) if filename_match else None
        if filename:
            file_part = (filename, content)
        else:
            fields[field_name] = content.decode(errors="replace")
    return fields, file_part


def bump_login_count():
    count = 0
    if os.path.exists(COUNT_FILE):
        try:
            count = int(open(COUNT_FILE).read().strip() or "0")
        except ValueError:
            count = 0
    count += 1
    with open(COUNT_FILE, "w") as f:
        f.write(str(count))
    return count


class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)

        if parsed.path == "/api/pdfs":
            pdf_dir = os.path.join(os.getcwd(), PDF_DIR_NAME)
            files = []
            if os.path.isdir(pdf_dir):
                for name in sorted(os.listdir(pdf_dir)):
                    if name.lower().endswith(".pdf"):
                        size = os.path.getsize(os.path.join(pdf_dir, name))
                        files.append({"name": name, "url": f"/pdfs/{urllib.parse.quote(name)}", "size": size})
            self._send_json({"files": files})
            return

        if parsed.path == "/api/admin/logins":
            qs = urllib.parse.parse_qs(parsed.query)
            password = (qs.get("password") or [""])[0]
            if password != ADMIN_PASSWORD:
                self._send_json({"error": "Invalid password"}, status=401)
                return

            entries = []
            by_day = {}
            if os.path.exists(LOG_FILE):
                with open(LOG_FILE, encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        parts = [p.strip() for p in line.split("|")]
                        if len(parts) < 3:
                            continue
                        timestamp = parts[0]
                        ip = parts[1].replace("ip=", "")
                        entries.append({"timestamp": timestamp, "ip": ip})
                        day = timestamp[:10]
                        by_day[day] = by_day.get(day, 0) + 1

            total = 0
            if os.path.exists(COUNT_FILE):
                try:
                    total = int(open(COUNT_FILE).read().strip() or "0")
                except ValueError:
                    total = 0

            self._send_json({
                "total": total,
                "by_day": by_day,
                "entries": entries[-100:]  # most recent 100
            })
            return

        super().do_GET()

    def _send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path == "/api/admin/upload-pdf":
            content_type = self.headers.get("Content-Type", "")
            if "multipart/form-data" not in content_type or "boundary=" not in content_type:
                self._send_json({"error": "Expected multipart/form-data"}, status=400)
                return

            length = int(self.headers.get("Content-Length", 0))
            if length <= 0:
                self._send_json({"error": "Empty request"}, status=400)
                return
            if length > MAX_UPLOAD_BYTES:
                self._send_json({"error": "File too large (25MB max)"}, status=413)
                return

            boundary = content_type.split("boundary=", 1)[1].strip().strip('"')
            body = self.rfile.read(length)
            fields, file_part = parse_multipart(body, boundary)

            if fields.get("password") != ADMIN_PASSWORD:
                self._send_json({"error": "Invalid admin password"}, status=401)
                return
            if not file_part:
                self._send_json({"error": "No file received"}, status=400)
                return

            filename, content = file_part
            filename = os.path.basename(filename).strip()
            if not filename.lower().endswith(".pdf"):
                self._send_json({"error": "Only .pdf files are allowed"}, status=400)
                return

            # keep only safe characters in the filename
            safe_name = re.sub(r'[^A-Za-z0-9._\- ]', "_", filename) or "upload.pdf"

            pdf_dir = os.path.join(os.getcwd(), PDF_DIR_NAME)
            os.makedirs(pdf_dir, exist_ok=True)

            # avoid overwriting an existing file with the same name
            base, ext = os.path.splitext(safe_name)
            target = os.path.join(pdf_dir, safe_name)
            counter = 1
            while os.path.exists(target):
                target = os.path.join(pdf_dir, f"{base} ({counter}){ext}")
                counter += 1

            with open(target, "wb") as f:
                f.write(content)

            final_name = os.path.basename(target)
            timestamp = datetime.datetime.now().isoformat(timespec="seconds")
            print(f"[ADMIN UPLOAD] {timestamp}  uploaded '{final_name}' ({len(content)} bytes)")

            self._send_json({
                "status": "uploaded",
                "name": final_name,
                "url": f"/{PDF_DIR_NAME}/{urllib.parse.quote(final_name)}"
            })
            return

        if self.path == "/api/login":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            try:
                data = json.loads(body)
            except Exception:
                data = {}

            # NOTE: username/password are intentionally read only to echo
            # a display name back to the browser -- never logged or stored.
            username = str(data.get("username", ""))[:200]

            timestamp = datetime.datetime.now().isoformat(timespec="seconds")
            client_ip = self.client_address[0]
            count = bump_login_count()

            line = f"{timestamp} | ip={client_ip} | login #{count}\n"
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(line)
            print(f"[LOGIN EVENT] {timestamp}  ip={client_ip}  total logins so far: {count}")

            response = {
                "token": "test-session-token",
                "name": username or "Test Student",
                "roll_no": "TEST-000"
            }
            body_out = json.dumps(response).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body_out)))
            self.end_headers()
            self.wfile.write(body_out)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass  # keep the terminal clean; only [LOGIN EVENT] lines print


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    server = http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"Nexus Campus running at http://localhost:{PORT}")
    print(f"Login events (no credentials) logged to: {os.path.abspath(LOG_FILE)}")
    print("Press Ctrl+C to stop.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
