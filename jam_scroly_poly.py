# ICON [[(-18.43, 14.69), (-18.43, 10.35), (10.19, 10.35), (7.91, 8.08), (10.95, 5.04), (18.43, 12.52), (10.95, 20.0), (7.91, 16.96), (10.19, 14.69), (-18.43, 14.69)], [(-12.14, 3.85), (-3.25, -20.0), (1.08, -20.0), (9.97, 3.85), (5.85, 3.85), (3.79, -2.22), (-5.85, -2.22), (-8.02, 3.85), (-12.14, 3.85)], [(-4.66, -5.69), (2.49, -5.69), (-0.98, -15.56), (-1.19, -15.56), (-4.66, -5.69)]]
# NAME Jam Scroly Poly
# DESC Digital signage
"""Presto web scroller.

Type a message on your phone and it scrolls across the Presto until
you send a new one. Wi-Fi details are read from secrets.py.
"""

import asyncio
import time

from presto import Presto

SCALE = 10          # text size: 8 px font x 10 = 80 px tall
SPEED = 120         # scroll speed in pixels per second
MAX_CHARS = 200     # longest message accepted
MAX_BODY = 4096     # largest form submission accepted, in bytes

presto = Presto()
display = presto.display
WIDTH, HEIGHT = display.get_bounds()

BLACK = display.create_pen(0, 0, 0)
WHITE = display.create_pen(255, 255, 255)
display.set_font("bitmap8")

# The message on screen, shared by the web server and the scroller
message = ""
message_width = 0
started = 0


def set_message(text):
    global message, message_width, started
    message = text
    message_width = display.measure_text(text, SCALE)
    started = time.ticks_ms()   # restart from the right-hand edge


def clean(text):
    """Make text safe for the built-in font (plain ASCII, one line)."""
    # Phone keyboards like to insert "smart" punctuation
    for fancy, plain in (("\u2018", "'"), ("\u2019", "'"),
                         ("\u201c", '"'), ("\u201d", '"'),
                         ("\u2013", "-"), ("\u2014", "-"),
                         ("\u2026", "..."), ("\r", " "), ("\n", " ")):
        text = text.replace(fancy, plain)
    text = "".join(c if " " <= c <= "~" else "?" for c in text)
    return text.strip()[:MAX_CHARS]


def show_status(text):
    """Small wrapped text, used while starting up."""
    display.set_pen(BLACK)
    display.clear()
    display.set_pen(WHITE)
    display.text(text, 10, 10, WIDTH - 20, 3)
    presto.update()


# ---------- Web server ----------

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Presto sign</title>
<style>
body { background: #000; color: #fff; font-family: sans-serif;
       max-width: 30em; margin: 0 auto; padding: 24px; }
input, button { box-sizing: border-box; width: 100%; font-size: 20px;
       padding: 14px; margin-top: 12px; border-radius: 8px; }
input { background: #111; color: #fff; border: 2px solid #fff; }
button { background: #fff; color: #000; border: 0; font-weight: bold; }
p { overflow-wrap: anywhere; }
</style>
</head>
<body>
<h1>Presto sign</h1>
<form method="post" action="/">
<input name="text" maxlength="%d" placeholder="Type your message"
       autocomplete="off" required autofocus>
<button type="submit">Show on Presto</button>
</form>
<p>%s</p>
</body>
</html>
"""


def escape(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;"))


def url_decode(value):
    value = value.replace(b"+", b" ")
    parts = value.split(b"%")
    out = bytearray(parts[0])
    for part in parts[1:]:
        try:
            out.append(int(part[:2], 16))
            out.extend(part[2:])
        except ValueError:
            out.extend(b"%" + part)
    try:
        return bytes(out).decode()
    except UnicodeError:
        return "?"


def form_value(body, name):
    for pair in body.split(b"&"):
        key, _, value = pair.partition(b"=")
        if key == name:
            return url_decode(value)
    return ""


async def read_request(reader):
    request = await reader.readline()
    parts = request.split()
    if len(parts) < 2:
        return None, None, b""
    method, path = parts[0], parts[1]

    length = 0
    while True:
        line = await reader.readline()
        if line in (b"\r\n", b"\n", b""):
            break
        name, _, value = line.partition(b":")
        if name.strip().lower() == b"content-length":
            length = int(value.strip())

    body = b""
    if 0 < length <= MAX_BODY:
        body = await reader.readexactly(length)
    return method, path, body


async def send(writer, status, body="", extra=""):
    data = body.encode()
    writer.write(("HTTP/1.1 %s\r\n"
                  "Content-Type: text/html; charset=utf-8\r\n"
                  "Content-Length: %d\r\n"
                  "Cache-Control: no-store\r\n"
                  "%s"
                  "Connection: close\r\n\r\n" % (status, len(data), extra)).encode())
    writer.write(data)
    await writer.drain()


async def handle_client(reader, writer):
    try:
        # Time out so an idle phone connection can't hang around forever
        method, path, body = await asyncio.wait_for(read_request(reader), 5)

        if method == b"POST" and path == b"/":
            text = clean(form_value(body, b"text"))
            if text:
                set_message(text)
                print("New message:", text)
            # Redirect, so refreshing the page doesn't resubmit the form
            await send(writer, "303 See Other", extra="Location: /\r\n")

        elif method == b"GET" and path == b"/":
            current = "Now scrolling: " + escape(message)
            # PAGE contains CSS "100%", so fill the blanks with replace()
            page = PAGE.replace("%d", str(MAX_CHARS)).replace("%s", current)
            await send(writer, "200 OK", page)

        elif method is not None:
            await send(writer, "404 Not Found", "Not found")

    except Exception as error:
        print("Request failed:", repr(error))

    finally:
        writer.close()
        await writer.wait_closed()


# ---------- Display ----------

async def scroll_forever():
    global started
    y = (HEIGHT - 8 * SCALE) // 2

    while True:
        travelled = time.ticks_diff(time.ticks_ms(), started) * SPEED // 1000
        x = WIDTH - travelled

        if x < -message_width:          # fully off the left: go again
            started = time.ticks_ms()
            x = WIDTH

        display.set_pen(BLACK)
        display.clear()
        display.set_pen(WHITE)
        # A very large wrap width keeps everything on one line
        display.text(message, x, y, 100000, SCALE)
        presto.update()

        await asyncio.sleep_ms(10)      # give the web server a turn


async def main(ip):
    set_message("Visit http://%s on your phone" % ip)
    await asyncio.start_server(handle_client, "0.0.0.0", 80)
    print("Web server running at http://%s" % ip)
    await scroll_forever()


show_status("Connecting to Wi-Fi...")

try:
    connected = presto.connect()
except Exception as error:
    show_status("Wi-Fi error: %s" % error)
    raise

if not connected:
    show_status("Wi-Fi failed. Check secrets.py and reset.")
    raise RuntimeError("Could not connect to Wi-Fi")

asyncio.run(main(presto.wifi.ipv4()))