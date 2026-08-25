import hashlib, hmac, json, time, urllib.request, urllib.error

BASE = "http://10.49.151.187"
SIGN_KEY = b"gla2_crew_sign_v1_2f9b6c8ad14e"

def sign(msg):
    return hmac.new(SIGN_KEY, msg.encode(), hashlib.sha256).hexdigest()

def post(path, obj):
    data = json.dumps(obj).encode()
    req = urllib.request.Request(BASE + path, data=data,
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())

def post_retry(path, obj):
    while True:
        r = post(path, obj)
        if r.get("error") == "too_fast":
            wait = float(r["need"]) - float(r["got"]) + 0.5
            print(f"  [rate-limit] waiting {wait:.1f}s")
            time.sleep(wait)
            continue
        return r

def checkpoint(sid, step, token):
    sig = sign(f"{sid}|{step}|{token}")
    return post_retry("/checkpoint", {"session_id": sid, "step": step, "token": token, "sig": sig})

def claim(sid, token, role):
    sig = sign(f"{sid}|claim|{token}")
    return post_retry("/claim", {"session_id": sid, "role": role, "token": token, "sig": sig})

def staff_role(order):
    s = f"heat5_stash{order[0]}_stash{order[1]}_stash{order[2]}_vault"
    return hashlib.sha1(s.encode()).hexdigest()

def run_session(role_mode):
    r = post("/session", {})
    sid, token, order = r["session_id"], r["token"], r["stash_order"]
    print(f"[*] session={sid} token={token} stash_order={order}")

    steps = ["heat5", f"stash{order[0]}", f"stash{order[1]}", f"stash{order[2]}", "vault"]
    for i, step in enumerate(steps, 1):
        r = checkpoint(sid, step, token)
        print(f"[{i}/{len(steps)}] {step} -> {json.dumps(r)}")
        token = r.get("token", token)

    role = staff_role(order) if role_mode == "staff" else "player"
    print(f"[*] claiming with role={role}")
    result = claim(sid, token, role)
    print(f"[!] CLAIM -> {json.dumps(result)}")
    return result

print("=" * 20, "PLAYER CLAIM (decoy)", "=" * 20)
run_session("player")
time.sleep(3)
print()
print("=" * 20, "STAFF CLAIM (real flag)", "=" * 20)
run_session("staff")
