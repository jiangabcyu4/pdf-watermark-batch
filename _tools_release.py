# -*- coding: utf-8 -*-
"""创建 Release 并上传资产（GitHub + Gitee），凭据取自系统凭据管理器"""
import json
import os
import subprocess
import sys
import urllib.request
import uuid

REPO_DIR = r"D:/workfile/任务/AI-work/26.12.14 尽调加水印/repo"
GH_OWNER, GH_REPO = "jiangabcyu4", "pdf-watermark-batch"
GT_OWNER, GT_REPO = "jaeyeon", "pdf-watermark-batch"
TAG = "v1.0.0"
NAME = "v1.0.0 首个版本"
BODY_FILE = os.path.join(REPO_DIR, "RELEASE_BODY.md")
ASSETS = [
    ("PDFWatermark-v1.0.0-onefile-win64.exe", "单文件版 exe"),
    ("PDFWatermark-v1.0.0-portable-win64.zip", "便携版 zip"),
]


def token(host):
    out = subprocess.run(["git", "credential", "fill"], input=f"protocol=https\nhost={host}\n\n",
                         capture_output=True, text=True, check=True).stdout
    for line in out.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1]
    raise RuntimeError("no token for " + host)


def req(url, data=None, headers=None, method=None, timeout=900):
    r = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        return resp.status, resp.read()


def gh_release(body):
    tk = token("github.com")
    payload = json.dumps({"tag_name": TAG, "name": NAME, "body": body,
                          "draft": False, "prerelease": False}).encode()
    st, raw = req(f"https://api.github.com/repos/{GH_OWNER}/{GH_REPO}/releases", payload,
                  {"Authorization": f"Bearer {tk}", "Accept": "application/vnd.github+json",
                   "Content-Type": "application/json"})
    rel = json.loads(raw)
    print("github release:", st, rel.get("html_url"))
    for fn, _ in ASSETS:
        p = os.path.join(REPO_DIR, "dist", fn)
        with open(p, "rb") as f:
            blob = f.read()
        url = (f"https://uploads.github.com/repos/{GH_OWNER}/{GH_REPO}/releases/"
               f"{rel['id']}/assets?name={urllib.parse.quote(fn)}")
        st2, raw2 = req(url, blob, {"Authorization": f"Bearer {tk}",
                                    "Content-Type": "application/octet-stream",
                                    "Content-Length": str(len(blob))})
        print("  upload", fn, st2, json.loads(raw2).get("browser_download_url"))
    return rel


def gitee_release(body):
    tk = token("gitee.com")
    payload = json.dumps({"access_token": tk, "tag_name": TAG, "name": NAME, "body": body,
                          "target_commitish": "main"}).encode()
    st, raw = req(f"https://gitee.com/api/v5/repos/{GT_OWNER}/{GT_REPO}/releases", payload,
                  {"Content-Type": "application/json"})
    rel = json.loads(raw)
    print("gitee release:", st, rel.get("html_url", rel))
    rid = rel.get("id")
    if not rid:
        return rel
    for fn, _ in ASSETS:
        p = os.path.join(REPO_DIR, "dist", fn)
        boundary = uuid.uuid4().hex
        with open(p, "rb") as f:
            blob = f.read()
        body_parts = []
        body_parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
                          f"filename=\"{fn}\"\r\nContent-Type: application/octet-stream\r\n\r\n".encode())
        body_parts.append(blob)
        body_parts.append(f"\r\n--{boundary}--\r\n".encode())
        data = b"".join(body_parts)
        url = (f"https://gitee.com/api/v5/repos/{GT_OWNER}/{GT_REPO}/releases/{rid}"
               f"/attach_files?access_token={tk}")
        st2, raw2 = req(url, data, {"Content-Type": f"multipart/form-data; boundary={boundary}"})
        print("  upload", fn, st2, raw2[:120])
    return rel


if __name__ == "__main__":
    body = open(BODY_FILE, encoding="utf-8").read()
    gh_release(body)
    gitee_release(body)
