# ICON [[(-11.58, 18.92), (-12.53, 18.87), (-14.08, 18.59), (-16.36, 17.71), (-17.35, 17.14), (-18.75, 16.08), (-19.97, 14.75), (-18.91, 14.56), (-17.26, 13.69), (-16.29, 12.57), (-15.93, 11.68), (-15.6, 8.92), (-14.84, 7.12), (-13.98, 6.06), (-13.04, 5.27), (-11.6, 4.53), (-10.5, 4.26), (-9.1, 4.19), (-7.66, 4.43), (-6.83, 4.74), (-5.65, 5.45), (-5.0, 6.02), (-4.0, 7.31), (-3.47, 8.47), (-3.27, 9.28), (-3.17, 10.81), (-3.37, 12.42), (-3.79, 13.73), (-4.61, 15.23), (-5.49, 16.29), (-6.49, 17.2), (-7.53, 17.89), (-8.55, 18.37), (-10.26, 18.82), (-11.53, 18.92)], [(-11.58, 14.71), (-10.23, 14.5), (-9.06, 13.87), (-8.31, 13.14), (-7.79, 12.33), (-7.44, 11.3), (-7.37, 10.55), (-7.55, 9.65), (-7.83, 9.2), (-8.74, 8.52), (-10.0, 8.46), (-10.93, 8.95), (-11.53, 10.03), (-11.67, 11.72), (-12.28, 13.84), (-12.61, 14.56), (-11.63, 14.71)], [(0.53, 6.29), (-5.26, 0.5), (13.58, -18.35), (14.02, -18.68), (15.31, -18.92), (16.49, -18.38), (19.37, -15.5), (19.9, -14.68), (19.97, -13.71), (19.41, -12.59), (0.53, 6.29)]]
# NAME Squibble
# DESC A drawing app for the Pimoroni Presto
# Squibble - draw on your phone, watch it replay on a Pimoroni Presto.
# Needs secrets.py on the Presto with WIFI_SSID and WIFI_PASSWORD.
import gc
import json
import time
import select
import socket
import network
from presto import Presto
from secrets import WIFI_SSID, WIFI_PASSWORD

MAX_PAUSE_MS = 1000     # longer gaps between strokes are shortened to this
END_HOLD_MS = 3000      # how long the finished picture stays before looping
MAX_BODY = 600000       # largest drawing accepted, in bytes

presto = Presto(full_res=True)
display = presto.display
WIDTH, HEIGHT = display.get_bounds()   # 480 x 480
BLACK = display.create_pen(0, 0, 0)
OFF_WHITE = display.create_pen(255, 200, 200)
presto.set_backlight(0.1)

PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<link rel="icon" type="image/png" href="/magic_wand_favicon.svg"/>
<link rel="apple-touch-icon">
<title>Squibble</title>
<style>
*{box-sizing:border-box}
body{margin:0;padding:12px;background:#2b3a8c;color:#fff;font-family:ui-rounded,system-ui,sans-serif;-webkit-touch-callout:none;-webkit-user-select:none;-ms-user-select:none;user-select:none}
main{max-width:480px;margin:auto}
h1{margin:0 0 8px;font-size:2rem;transform:rotate(-2deg)}
canvas{display:block;width:100%;aspect-ratio:1;background:#F0E4C9;border-radius:6px;touch-action:none}
.row{display:flex;gap:8px;align-items:center;margin-top:10px}
button,input[type=color]{min-height:44px;border:0;border-radius:22px}
button{flex:1;background:#fff;color:#1c2660;font:600 1rem ui-rounded,system-ui,sans-serif}
#send{background:#ffd23f;font-size:1.2rem}
.sw{flex:1;min-width:0;border:3px solid #ffffff55}
.sw.on{border-color:#fff;transform:scale(1.15)}
input[type=color]{width:44px;flex:none;background:none;padding:0}
input[type=range]{flex:1;height:44px}
#dotbox{width:62px;display:flex;justify-content:center}
#dot{border-radius:50%;border:1px solid #fff}
#msg{min-height:1.4em;margin:8px 0;text-align:center}
</style></head><body><main>
<h1>Squibble</h1>
<canvas id="c" width="480" height="480"></canvas>
<div class="row" id="swatches"><input type="color" id="colour" value="#000000" aria-label="Any colour"></div>
<div class="row"><input type="range" id="size" min="2" max="60" step="2" value="8" aria-label="Pen size"><div id="dotbox"><div id="dot"></div></div></div>
<div class="row"><button id="undo">Undo</button><button id="clear">Clear</button><button id="save">Save</button><button id="load">Load</button></div>
<div class="row"><button id="send">Send</button></div>
<p id="msg" role="status"></p>
<input type="file" id="file" hidden>
</main><script>
const $=id=>document.getElementById(id), cv=$('c'), g=cv.getContext('2d');
let strokes=[], cur=null, pid=null, last=0;

function seg(s,x0,y0,x1,y1){
  g.strokeStyle=g.fillStyle=s.c; g.lineWidth=s.s; g.lineCap='round';
  g.beginPath();
  if(x0===x1&&y0===y1){g.arc(x0,y0,s.s/2,0,7);g.fill();}
  else{g.moveTo(x0,y0);g.lineTo(x1,y1);g.stroke();}
}
function redraw(){
  g.clearRect(0,0,480,480);
  for(const s of strokes){
    const p=s.p;
    seg(s,p[0],p[1],p[0],p[1]);
    for(let i=3;i<p.length;i+=3) seg(s,p[i-3],p[i-2],p[i],p[i+1]);
  }
}
function pos(e){
  const r=cv.getBoundingClientRect(), f=v=>Math.max(0,Math.min(479,Math.round(v)));
  return [f((e.clientX-r.left)*480/r.width), f((e.clientY-r.top)*480/r.height)];
}
function add(e){
  const [x,y]=pos(e), p=cur.p, n=p.length;
  if(n&&Math.hypot(x-p[n-3],y-p[n-2])<2) return;
  const now=performance.now();
  const dt=last?Math.round(now-last):0;
  last=now; p.push(x,y,dt);
  seg(cur,n?p[n-3]:x,n?p[n-2]:y,x,y);
}
cv.onpointerdown=e=>{
  if(pid!==null) return;
  pid=e.pointerId; cv.setPointerCapture(pid);
  cur={c:$('colour').value,s:+$('size').value,p:[]};
  strokes.push(cur); add(e);
};
cv.onpointermove=e=>{if(e.pointerId===pid) add(e);};
cv.onpointerup=cv.onpointercancel=e=>{if(e.pointerId===pid){pid=null;cur=null;}};

function pen(){
  const d=$('dot'), px=$('size').value*cv.clientWidth/480;
  d.style.width=d.style.height=px+'px';
  d.style.background=$('colour').value;
  document.querySelectorAll('.sw').forEach(b=>b.classList.toggle('on',b.dataset.c===$('colour').value));
}
['#000000','#e6261f','#f98e1d','#ffe119','#2fb344','#1e7fe0','#8e44ad','#ffffff'].forEach(c=>{
  const b=document.createElement('button');
  b.className='sw'; b.dataset.c=c; b.style.background=c; b.setAttribute('aria-label','Colour '+c);
  b.onclick=()=>{$('colour').value=c;pen();};
  $('swatches').insertBefore(b,$('colour'));
});
$('colour').oninput=$('size').oninput=pen;
pen();

const doc=()=>JSON.stringify({app:'Squibble',version:1,colour:$('colour').value,size:+$('size').value,strokes});
const say=t=>$('msg').textContent=t;

$('undo').onclick=()=>{strokes.pop();redraw();};
$('clear').onclick=()=>{strokes=[];last=0;redraw();say('Canvas cleared');};
$('save').onclick=()=>{
  const d=new Date(), z=n=>String(n).padStart(2,'0');
  const name=`${d.getFullYear()}-${z(d.getMonth()+1)}-${z(d.getDate())}_${z(d.getHours())}-${z(d.getMinutes())}-${z(d.getSeconds())}.squibble`;
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([doc()],{type:'application/octet-stream'}));
  a.download=name; document.body.appendChild(a); a.click(); a.remove();
  say('Saving '+name);
};
$('load').onclick=()=>$('file').click();
$('file').onchange=async e=>{
  const f=e.target.files[0]; if(!f) return;
  try{
    const j=JSON.parse(await f.text());
    if(j.app!=='Squibble'||!Array.isArray(j.strokes)) throw 0;
    strokes=j.strokes; last=0;
    $('colour').value=j.colour; $('size').value=j.size;
    pen(); redraw(); say('Loaded '+f.name);
  }catch(_){say('That file is not a Squibble drawing. Pick a .squibble file.');}
  e.target.value='';
};
$('send').onclick=async()=>{
  if(!strokes.length) return say('Draw something first');
  say('Sending...');
  try{
    const r=await fetch('/send',{method:'POST',body:doc()});
    say(r.ok?'Sent. Watch your Presto!':'The Presto could not read that drawing. It may be too big.');
  }catch(_){say('Could not reach the Presto. Check you are on the same WiFi.');}
};
</script></body></html>"""


def message(*lines):
    display.set_pen(BLACK)
    display.clear()
    display.set_pen(OFF_WHITE)
    display.set_font("bitmap8")
    for i, text in enumerate(lines):
        display.text(text, 20, 160 + i * 50, WIDTH - 20, 3)
    presto.update()


def connect():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    while not wlan.isconnected():
        message("Squibble", "Connecting to WiFi...")
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        for _ in range(40):
            if wlan.isconnected():
                break
            time.sleep(0.5)
    return wlan.ifconfig()[0]


def dab(x0, y0, x1, y1, r):
    # Stamp overlapping circles, giving round ends and joins like the phone.
    dx, dy = x1 - x0, y1 - y0
    n = max(abs(dx), abs(dy)) // max(1, r // 3) + 1
    for i in range(1, n + 1):
        display.circle(x0 + dx * i // n, y0 + dy * i // n, r)


def replay(strokes):
    # Yields the wait in ms before each point, then draws it.
    while True:
        display.set_pen(OFF_WHITE)
        display.clear()
        for colour, r, p in strokes:
            pen = display.create_pen(*colour)
            for i in range(0, len(p), 3):
                yield min(p[i + 2], MAX_PAUSE_MS)
                j = i - 3 if i else 0
                display.set_pen(pen)
                dab(p[j], p[j + 1], p[i], p[i + 1], r)
        yield END_HOLD_MS


def parse(body):
    strokes = []
    for s in json.loads(body)["strokes"]:
        c = s["c"]
        colour = (int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16))
        p = [int(v) for v in s["p"]]
        if p and len(p) % 3 == 0:
            strokes.append((colour, max(1, int(s["s"]) // 2), p))
    if not strokes:
        raise ValueError("empty drawing")
    return strokes


def reply(conn, status, kind, body):
    conn.sendall("HTTP/1.1 {}\r\nContent-Type: {}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n".format(status, kind, len(body)))
    conn.sendall(body)


def handle(conn):
    # Returns a list of strokes if a new drawing arrived, otherwise None.
    conn.settimeout(4)
    data = bytearray()
    while b"\r\n\r\n" not in data:
        chunk = conn.recv(1024)
        if not chunk or len(data) > 4096:
            return None
        data.extend(chunk)
    end = bytes(data).find(b"\r\n\r\n")
    head = bytes(data[:end]).decode()
    body = data[end + 4:]

    if head.startswith("GET / "):
        reply(conn, "200 OK", "text/html; charset=utf-8", PAGE.encode())
    elif head.startswith("POST /send "):
        length = 0
        for line in head.split("\r\n"):
            if line.lower().startswith("content-length:"):
                length = int(line.split(":")[1])
        if length > MAX_BODY:
            reply(conn, "413 Too Large", "text/plain", b"too big")
            return None
        while len(body) < length:
            chunk = conn.recv(2048)
            if not chunk:
                return None
            body.extend(chunk)
        try:
            gc.collect()
            strokes = parse(body)
        except (ValueError, KeyError, TypeError, MemoryError):
            reply(conn, "400 Bad Request", "text/plain", b"bad drawing")
            return None
        reply(conn, "200 OK", "text/plain", b"ok")
        return strokes
    elif head.startswith("GET /magic_wand_favicon.svg "):
        try:
            with open("/magic_wand_favicon.svg", "rb") as f:
                icon = f.read()
            reply(conn, "200 OK", "image/svg+xml", icon)
        except OSError:
            reply(conn, "404 Not Found", "text/plain", b"not found")
    elif head.startswith("GET /apple-touch-icon.png "):
        try:
            with open("/apple-touch-icon.png", "rb") as f:
                icon = f.read()
            reply(conn, "200 OK", "image/png", icon)
        except OSError:
            reply(conn, "404 Not Found", "text/plain", b"not found")
    else:
        reply(conn, "404 Not Found", "text/plain", b"not found")
    return None


def main():
    ip = connect()
    server = socket.socket()
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("0.0.0.0", 80))
    server.listen(3)
    poller = select.poll()
    poller.register(server, select.POLLIN)

    message("Squibble", "On your phone, open:", "http://" + ip)
    print("Squibble is at http://" + ip)

    anim = None
    due = 0
    while True:
        if poller.poll(5):
            conn, _ = server.accept()
            try:
                strokes = handle(conn)
                if strokes:
                    anim = replay(strokes)
                    due = time.ticks_ms()
            except OSError as e:
                print("Connection error:", e)
            finally:
                conn.close()
            gc.collect()

        if anim:
            drew = 0
            while drew < 50 and time.ticks_diff(time.ticks_ms(), due) >= 0:
                due = time.ticks_add(due, next(anim))
                drew += 1
            if drew:
                presto.update()


main()