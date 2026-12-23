#!/usr/bin/env python3
"""Download an OCI image (single platform) into an OCI layout using parallel
curl range requests through the local SOCKS5 mirror; for use when docker pull
stalls through the daemon proxy. Verifies all sha256 digests."""
import concurrent.futures as cf
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time

PROXY = "socks5h://192.168.123.6:1080"
CHUNK = 8 * 1024 * 1024
WORKERS = 8


class Token:
    def __init__(self, url):
        self.url = url
        self.lock = threading.Lock()
        self.tok = None
        self.exp = 0

    def get(self, force=False):
        with self.lock:
            now = time.time()
            if force or not self.tok or now > self.exp - 30:
                for attempt in range(5):
                    r = subprocess.run(
                        ["curl", "-sS", "--max-time", "25", "-x", PROXY, self.url],
                        capture_output=True, text=True)
                    try:
                        d = json.loads(r.stdout)
                        t = d.get("token") or d.get("access_token")
                        if t:
                            self.tok = t
                            self.exp = now + int(d.get("expires_in", 300))
                            break
                    except Exception:
                        pass
                    time.sleep(2)
                if not self.tok:
                    raise RuntimeError("token fetch failed")
            return self.tok


def fetch_chunk(url, tok, start, end, out, idx):
    expect = end - start + 1
    for attempt in range(6):
        if os.path.exists(out):
            os.unlink(out)
        cmd = ["curl", "-sS", "-L", "--fail", "--connect-timeout", "20",
               "--max-time", "180", "-x", PROXY]
        for h, _ in tok:
            pass
        # headers are supplied by caller via closure-like globals below
        cmd += ["-r", "%d-%d" % (start, end), "url_placeholder"]
        break
    raise NotImplementedError


def download_blob(name, digest, size, url_base, token_mgr, dest_dir):
    hexd = digest.split(":", 1)[1]
    out = os.path.join(dest_dir, hexd)
    if os.path.exists(out) and os.path.getsize(out) == size:
        h = hashlib.sha256()
        with open(out, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
        if h.hexdigest() == hexd:
            print("[%s] cached %s (%d)" % (name, hexd[:12], size), flush=True)
            return out
        os.unlink(out)
    if size == 0:
        open(out, "wb").close()
        return out
    chunks = []
    pos = 0
    i = 0
    while pos < size:
        end = min(size - 1, pos + CHUNK - 1)
        chunks.append((i, pos, end))
        pos = end + 1
        i += 1
    tmp = out + ".parts"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)

    def get_token():  # URL is provided by caller as closure
        return token_mgr.get()

    # closure values set on function attributes by wrapper
    url_func = getattr(download_blob, "url_func")
    tok_get = getattr(download_blob, "tok_get")

    def do_chunk(item):
        idx, start, end = item
        expect = end - start + 1
        path = os.path.join(tmp, "%05d.part" % idx)
        last_err = ""
        for attempt in range(8):
            token = tok_get(force=(attempt > 0 and attempt % 2 == 0))
            url = url_func(digest)
            cmd = ["curl", "-sS", "-L", "--fail", "--connect-timeout", "15",
                   "--max-time", "45", "--speed-time", "10", "--speed-limit", "5000",
                   "-x", PROXY,
                   "-H", "Authorization: Bearer " + token,
                   "-r", "%d-%d" % (start, end),
                   "-o", path,
                   "-w", "%{http_code}", url]
            r = subprocess.run(cmd, capture_output=True, text=True)
            code = r.stdout.strip()[-3:]
            if r.returncode == 0 and os.path.exists(path) and os.path.getsize(path) == expect:
                return idx, expect
            last_err = "rc=%s code=%s err=%s" % (r.returncode, code, (r.stderr or "")[:120])
            if code in ("401", "403"):
                tok_get(force=True)
            time.sleep(min(2 * (attempt + 1), 8))
        raise RuntimeError("chunk %s %d failed: %s" % (digest, idx, last_err))

    total = 0
    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = [ex.submit(do_chunk, c) for c in chunks]
        for n, fut in enumerate(cf.as_completed(futs), 1):
            idx, got = fut.result()
            total += got
            if n % max(1, len(chunks) // 8) == 0 or n == len(chunks):
                dt = max(time.time() - t0, 0.001)
                print("[%s] %s %d/%d chunks %.1f/%.1f MiB %.2f MiB/s" % (
                    name, hexd[:12], n, len(chunks), total / 1048576,
                    size / 1048576, total / 1048576 / dt), flush=True)
    with open(out, "wb") as fo:
        for idx, _, _ in chunks:
            p = os.path.join(tmp, "%05d.part" % idx)
            with open(p, "rb") as fi:
                shutil.copyfileobj(fi, fo, 1 << 20)
    shutil.rmtree(tmp, ignore_errors=True)
    h = hashlib.sha256()
    with open(out, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    if h.hexdigest() != hexd or os.path.getsize(out) != size:
        raise RuntimeError("verify failed for %s" % digest)
    print("[%s] done %s (%d) in %.1fs" % (name, hexd[:12], size, time.time() - t0), flush=True)
    return out


def main():
    name = sys.argv[1]
    ref = sys.argv[2]
    manifest_path = sys.argv[3]
    config_path = sys.argv[4]
    token_url = sys.argv[5]
    registry = sys.argv[6]
    repo = sys.argv[7]
    root = sys.argv[8]
    oci = os.path.join(root, "oci")
    blobdir = os.path.join(oci, "blobs", "sha256")
    os.makedirs(blobdir, exist_ok=True)
    tok = Token(token_url)

    manifest = open(manifest_path, "rb").read()
    config = open(config_path, "rb").read()
    md = hashlib.sha256(manifest).hexdigest()
    cd = hashlib.sha256(config).hexdigest()
    with open(os.path.join(blobdir, md), "wb") as f:
        f.write(manifest)
    with open(os.path.join(blobdir, cd), "wb") as f:
        f.write(config)

    def make_url(digest):
        return "https://%s/v2/%s/blobs/%s" % (registry, repo, digest)

    def tok_get(force=False):
        return tok.get(force=force)

    download_blob.url_func = staticmethod(make_url)
    download_blob.tok_get = staticmethod(tok_get)
    m = json.loads(manifest)
    layers = m["layers"]
    total = sum(x["size"] for x in layers)
    print("[%s] image %s manifest %s layers=%d total=%.1f MiB" % (
        name, ref, md[:12], len(layers), total / 1048576), flush=True)
    for i, layer in enumerate(layers, 1):
        print("[%s] layer %d/%d %s %.1f MiB" % (
            name, i, len(layers), layer["digest"][:12], layer["size"] / 1048576), flush=True)
        download_blob(name, layer["digest"], layer["size"], None, tok, blobdir)

    index = {
        "schemaVersion": 2,
        "mediaType": "application/vnd.oci.image.index.v1+json",
        "manifests": [{
            "mediaType": m.get("mediaType", "application/vnd.oci.image.manifest.v1+json"),
            "digest": "sha256:" + md,
            "size": len(manifest),
            "annotations": {
                "io.containerd.image.name": ref,
                "org.opencontainers.image.ref.name": ref.rsplit(":", 1)[-1],
            },
        }],
    }
    with open(os.path.join(oci, "index.json"), "w") as f:
        json.dump(index, f)
    with open(os.path.join(oci, "oci-layout"), "w") as f:
        f.write('{"imageLayoutVersion":"1.0.0"}')
    print("[%s] OCI layout ready: %s" % (name, oci), flush=True)


if __name__ == "__main__":
    main()
