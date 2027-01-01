"""Web dashboard on http://localhost:8000 (standard library only)."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String

PAGE = b"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Vacuum cell</title>
  <style>
    body {
      font-family: sans-serif;
      background: #111827;
      color: #f9fafb;
      margin: 2rem;
    }
    .c {
      display: inline-block;
      background: #1f2937;
      padding: 1rem 1.5rem;
      margin: .4rem;
      border-radius: 8px;
      min-width: 10rem;
    }
    b {
      display: block;
      font-size: 1.8rem;
    }
    meter {
      width: 100%;
      height: 2rem;
    }
    li {
      margin: .2rem;
    }
  </style>
</head>
<body>

  <h1>Smart vacuum gripping cell</h1>

  <svg viewBox="0 0 600 260" style="width:100%;max-width:700px;background:#1f2937;border-radius:8px">
    <rect x="40" y="210" width="180" height="14" fill="#6b7280"/>
    <text x="80" y="245" fill="#f9fafb">Conveyor</text>

    <rect x="380" y="210" width="180" height="14" fill="#16a34a"/>
    <text x="445" y="245" fill="#f9fafb">Good box</text>

    <rect x="20" y="20" width="560" height="10" fill="#9ca3af"/>

    <g id="box">
      <rect id="br" x="-35" y="-40" width="70" height="40" fill="#94a3b8"/>
      <text id="bt" y="-15" text-anchor="middle" font-size="12"></text>
    </g>

    <g id="arm">
      <rect x="-6" y="-200" width="12" height="200" fill="#d1d5db"/>
      <rect x="-28" y="0" width="56" height="10" fill="#f59e0b"/>
      <path d="M-22 10h16l4 10h-24zM6 10h16l4 10H2z" fill="#38bdf8"/>
    </g>

    <text id="msg" x="300" y="60" text-anchor="middle" font-size="18" fill="#f9fafb"></text>
  </svg>

  <br>

  <div class="c">State<b id="s">-</b></div>
  <div class="c">Part<b id="p">-</b></div>
  <div class="c">Gripper<b id="g">-</b></div>
  <div class="c">Placed<b id="ok">0</b></div>
  <div class="c">Rejected<b id="no">0</b></div>

  <h3>Vacuum: <span id="v">0</span> kPa</h3>
  <meter id="m" min="0" max="60"></meter>

  <h3>Events</h3>
  <ul id="e"></ul>

  <script>
    const $ = i => document.getElementById(i);
    let last = '';
    const colors = {
      steel: '#94a3b8',
      glass: '#bae6fd',
      wood: '#d97706',
      cardboard: '#c8a27a',
      fabric: '#f9a8d4'
    };

    let x = 130, y = 80, state = 'IDLE', part = null, result = '', until = 0, started = 0;

    function draw(t) {
      let tx = 130, ty = 80, bx = 130, by = 210;

      if (state === 'GRIPPING') {
        ty = 150;
      }

      if (state === 'MOVING') {
        const f = Math.min((t - started) / 1800, 1);
        tx = 130 + 340 * f;
        ty = f < 0.2 ? 150 - 70 * f / 0.2 : f > 0.8 ? 80 + 70 * (f - 0.8) / 0.2 : 80;
      }

      x += (tx - x) * 0.15;
      y += (ty - y) * 0.15;

      if (state === 'MOVING') {
        bx = x;
        by = y + 60;
      }

      const done = t < until;
      if (done && result.startsWith('placed')) {
        bx = 470;
      }

      $('arm').setAttribute('transform', `translate(${x},${y})`);
      $('box').setAttribute('transform', `translate(${bx},${by})`);
      $('br').setAttribute('stroke', done && result.startsWith('rejected') ? '#ef4444' : 'none');
      $('br').setAttribute('stroke-width', 5);

      if (part) {
        $('br').setAttribute('fill', colors[part.material]);
        $('bt').textContent = part.material;
      }

      $('box').style.display = part && (state !== 'IDLE' || done) ? '' : 'none';
      $('msg').textContent = done ? result.toUpperCase() : '';
      $('msg').setAttribute('fill', result.startsWith('placed') ? '#4ade80' : '#f87171');

      requestAnimationFrame(draw);
    }

    requestAnimationFrame(draw);

    setInterval(async () => {
      const d = await (await fetch('/status')).json();
      if (!d.state) return;

      if (d.state !== state) {
        state = d.state;
        started = performance.now();
      }

      part = d.part;
      $('s').textContent = d.state;
      $('ok').textContent = d.placed;
      $('no').textContent = d.rejected;
      $('v').textContent = d.vacuum_kpa;
      $('m').value = d.vacuum_kpa;

      if (d.part) {
        $('p').textContent = d.part.material + ' ' + d.part.mass + ' kg';
      }

      $('g').textContent = d.plan ? d.plan.count + ' x ' + d.plan.diameter_mm + ' mm' : 'none';

      const k = d.placed + d.rejected;
      if (d.last_event && k !== last) {
        last = k;
        result = d.last_event;
        until = performance.now() + 2000;
        const li = document.createElement('li');
        li.textContent = 'Part ' + d.last_part + ' ' + d.last_event;
        $('e').prepend(li);
      }
    }, 100);
  </script>

</body>
</html>"""



class Dashboard(Node):
    def __init__(self):
        super().__init__('dashboard')
        self.latest = {}
        self.event = {}
        self.create_subscription(String, 'cell_status', self.on_status, 50)

        node = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == '/status':
                    body = json.dumps({**node.latest, **node.event}).encode()
                    kind = 'application/json'
                else:
                    body, kind = PAGE, 'text/html'
                self.send_response(200)
                self.send_header('Content-Type', kind)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(('0.0.0.0', 8000), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()

    def on_status(self, msg):
        self.latest = json.loads(msg.data)
        if self.latest['event']:
            self.event = {'last_event': self.latest['event'],
                          'last_part': self.latest['part']['id']}


def main():
    rclpy.init()
    try:
        rclpy.spin(Dashboard())
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
