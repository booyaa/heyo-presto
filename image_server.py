#!/usr/bin/env python3
"""
Simple HTTP server that serves signage.jpg on requests to /
"""

import http.server
import socketserver
import os
from urllib.parse import urlparse

class ImageHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        # Parse the URL path
        parsed_path = urlparse(self.path)
        
        # Only serve the image on requests to /
        if parsed_path.path == '/':
            self.serve_image()
        else:
            self.send_error(404, "File not found")
    
    def serve_image(self):
        """Serve the signage.jpg image"""
        image_path = 'signage.jpg'
        
        # Check if the image file exists
        if not os.path.exists(image_path):
            self.send_error(404, "Image file not found")
            return
        
        try:
            # Get file size
            file_size = os.path.getsize(image_path)
            
            # Send response headers
            self.send_response(200)
            self.send_header('Content-Type', 'image/jpeg')
            self.send_header('Content-Length', str(file_size))
            self.send_header('Cache-Control', 'public, max-age=3600')  # Cache for 1 hour
            self.end_headers()
            
            # Send the image file
            with open(image_path, 'rb') as f:
                self.wfile.write(f.read())
                
        except Exception as e:
            print(f"Error serving image: {e}")
            self.send_error(500, "Internal server error")

def run_server(port=8000):
    """Run the HTTP server"""
    handler = ImageHandler
    
    with socketserver.TCPServer(("", port), handler) as httpd:
        print(f"Server running at http://localhost:{port}/")
        print(f"Serving signage.jpg on requests to /")
        print("Press Ctrl+C to stop the server")
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")

if __name__ == "__main__":
    import sys
    
    # Allow custom port via command line argument
    port = 8000
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print("Invalid port number. Using default port 8000.")
    
    run_server(port)
