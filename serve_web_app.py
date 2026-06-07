import http.server
import os
import socketserver
import webbrowser


PORT = 8000


class ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


def main():
    project_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(project_dir)

    handler = http.server.SimpleHTTPRequestHandler
    url = f"http://127.0.0.1:{PORT}/index.html"

    with ReusableTCPServer(("127.0.0.1", PORT), handler) as server:
        print(f"Serving RouteCraft Transit Desk at {url}")
        print("Press Ctrl+C to stop the server.")

        try:
            webbrowser.open(url)
        except Exception:
            pass

        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")


if __name__ == "__main__":
    main()
