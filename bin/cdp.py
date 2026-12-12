#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cdp.py —— 直接对手机浏览器下命令（Chrome DevTools Protocol）

为什么有它：截图找坐标点按钮太笨、会点歪。小米浏览器（com.android.browser）
是 Chrome 122 内核且调试口开着，走 ADB 转发出来就能用 JS 精确操作页面。

前置（只需一次，App 重启后 socket 号会变，用 setup 子命令重来）：
    adb shell cat /proc/net/unix | grep devtools      # 找 @xxx_webview_devtools_remote_<pid>
    adb forward tcp:19222 localabstract:xxx_webview_devtools_remote_<pid>

用法：
    cdp.py setup            自动找 socket、建转发、验证
    cdp.py list             列所有页面（标题+网址+id）
    cdp.py url              当前页面网址
    cdp.py text             页面可见文字
    cdp.py eval "<js>"      执行 JS 并打印返回值
    cdp.py goto <url>       打开网址
    cdp.py click "<选择器>"  点击元素（CSS 选择器或 ::文字::）
    cdp.py fill "<选择器>" "<值>"   填输入框（含 React 受控组件）
    cdp.py shot <文件.png>  调 CDP 截图（不占屏幕锁）

选择器语法：CSS 用原生；想按文字点就写  ::生成令牌::   （包含匹配，取第一个可点的）
"""
import json
import os
import re
import subprocess
import sys

PORT = os.environ.get("CDP_PORT", "19222")
BASE = f"http://127.0.0.1:{PORT}"
ADB = ["adb", "-s", os.environ.get("ANDROID_SERIAL", "emulator-5554")]


def _adb(*args, **kw):
    return subprocess.run(ADB + list(args), capture_output=True, text=True, timeout=30, **kw)


def find_socket():
    out = _adb("shell", "cat /proc/net/unix").stdout
    cands = []
    for line in out.splitlines():
        m = re.search(r"@(\w*devtools_remote\w*)", line)
        if m:
            cands.append(m.group(1))
    # 优先带 browser/webview 的
    cands.sort(key=lambda s: (0 if "browser" in s else 1, s))
    return cands


def setup(quiet=False):
    cands = find_socket()
    if not cands:
        print("没找到 devtools socket：这个浏览器没开调试", file=sys.stderr)
        return None
    sock = cands[0]
    _adb("forward", f"tcp:{PORT}", f"localabstract:{sock}")
    import urllib.request
    try:
        with urllib.request.urlopen(BASE + "/json/version", timeout=6) as r:
            ver = json.load(r)
    except Exception as e:
        print(f"转发失败：{e}", file=sys.stderr)
        return None
    if not quiet:
        print(f"ok  socket={sock}  {ver.get('Browser')}  pkg={ver.get('Android-Package')}")
    return ver


def pages():
    import urllib.request
    with urllib.request.urlopen(BASE + "/json/list", timeout=8) as r:
        return json.load(r)


def pick_page(want_url=None):
    ps = [p for p in pages() if p.get("type") == "page"]
    if want_url:
        for p in ps:
            if want_url in (p.get("url") or ""):
                return p
    # 默认：非 about:blank 且已 attach 的
    for p in ps:
        if p.get("url", "").startswith("http") and p.get("description", "").find('"attached":true') >= 0:
            return p
    for p in ps:
        if p.get("url", "").startswith("http"):
            return p
    return ps[0] if ps else None


def ws_connect(url=None):
    import websocket
    p = pick_page(url)
    if not p:
        raise SystemExit("没有可用页面")
    return websocket.create_connection(p["webSocketDebuggerUrl"], timeout=25,
                                       suppress_origin=True, enable_multithread=False)


_rid = [0]


def send(ws, method, params=None, wait=True):
    _rid[0] += 1
    mid = _rid[0]
    ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
    if not wait:
        return None
    while True:
        msg = json.loads(ws.recv())
        if msg.get("id") == mid:
            return msg


def evaluate(js, ws=None, await_promise=False):
    own = ws is None
    if own:
        ws = ws_connect()
    r = send(ws, "Runtime.evaluate", {
        "expression": js,
        "returnByValue": True,
        "awaitPromise": await_promise,
        "userGesture": True,
    })
    if own:
        ws.close()
    res = r.get("result", {})
    if "exceptionDetails" in res:
        return {"error": res["exceptionDetails"].get("text"), "detail": str(res["exceptionDetails"])[:400]}
    return res.get("result", {}).get("value")


JS_FIND = r"""
(function(sel){
  function byText(t){
    var all=document.querySelectorAll('a,button,input[type=submit],[role=button],summary,label,span,div');
    var best=null;
    for(var i=0;i<all.length;i++){
      var el=all[i];
      var s=(el.innerText||el.value||el.getAttribute('aria-label')||'').trim();
      if(s && s.indexOf(t)>=0){
        var r=el.getBoundingClientRect();
        if(r.width>0 && r.height>0){ if(!best||r.width*r.height<best._a){ el._a=r.width*r.height; best=el; } }
      }
    }
    return best;
  }
  var el = sel.slice(0,2)==='::' ? byText(sel.slice(2,-2)) : document.querySelector(sel);
  return el;
})(SEL)
"""


def find_el(ws, sel):
    js = "var SEL=" + json.dumps(sel) + ";\n" + JS_FIND
    return js


def click(sel):
    ws = ws_connect()
    js = find_el(ws, sel) + """
if(!el) return 'NOT_FOUND';
el.scrollIntoView({block:'center'});
el.click();
return 'CLICKED ' + ((el.innerText||el.value||el.tagName)+'').slice(0,60);
"""
    out = evaluate(js, ws)
    ws.close()
    return out


def fill(sel, val):
    ws = ws_connect()
    js = find_el(ws, sel) + """
if(!el) return 'NOT_FOUND';
var proto = el.tagName==='TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
var setter = Object.getOwnPropertyDescriptor(proto,'value').set;
el.focus();
setter.call(el, VAL);
el.dispatchEvent(new Event('input',{bubbles:true}));
el.dispatchEvent(new Event('change',{bubbles:true}));
return 'FILLED len=' + el.value.length;
"""
    js = js.replace("VAL", json.dumps(val))
    out = evaluate(js, ws)
    ws.close()
    return out


def shot(path):
    import base64
    ws = ws_connect()
    r = send(ws, "Page.captureScreenshot", {"format": "png"})
    ws.close()
    data = r.get("result", {}).get("data")
    if not data:
        return "截图失败: " + str(r)[:200]
    with open(path, "wb") as f:
        f.write(base64.b64decode(data))
    return f"saved {path} {os.path.getsize(path)} bytes"


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    cmd = sys.argv[1]
    try:
        if cmd == "setup":
            return 0 if setup() else 1
        if cmd == "list":
            for p in pages():
                if p.get("type") == "page":
                    print(f"{p['id'][:8]}  {p.get('url','')[:70]}  | {p.get('title','')[:40]}")
            return 0
        if cmd == "url":
            ws = ws_connect()
            print(evaluate("location.href", ws))
            ws.close()
            return 0
        if cmd == "text":
            ws = ws_connect()
            print(evaluate("document.body.innerText", ws))
            ws.close()
            return 0
        if cmd == "eval":
            print(json.dumps(evaluate(sys.argv[2]), ensure_ascii=False, indent=1)[:6000])
            return 0
        if cmd == "goto":
            ws = ws_connect()
            print(evaluate("location.href=" + json.dumps(sys.argv[2]) + ",'nav'", ws))
            ws.close()
            return 0
        if cmd == "click":
            print(click(sys.argv[2]))
            return 0
        if cmd == "fill":
            print(fill(sys.argv[2], sys.argv[3]))
            return 0
        if cmd == "shot":
            print(shot(sys.argv[2]))
            return 0
        print(__doc__)
        return 2
    except Exception as e:
        print(f"出错：{type(e).__name__}: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
