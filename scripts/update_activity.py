#!/usr/bin/env python3
import json, os, sys, urllib.request, datetime
from collections import Counter

USER = os.environ.get("GH_USER", "cainstudio")
TOKEN = os.environ.get("GITHUB_TOKEN")
API = "https://api.github.com"

def req(url):
    headers = {"Accept":"application/vnd.github+json","User-Agent":"cain-activity"}
    if TOKEN: headers["Authorization"] = f"Bearer {TOKEN}"
    r = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(r, timeout=30) as resp:
        return json.loads(resp.read()), resp.headers

def paged(url, limit=5):
    items=[]
    for page in range(1, limit+1):
        sep = "&" if "?" in url else "?"
        data,_ = req(f"{url}{sep}per_page=100&page={page}")
        if not isinstance(data,list) or not data: break
        items.extend(data)
        if len(data)<100: break
    return items

def main():
    now = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%SZ")
    # public repos
    repos = paged(f"{API}/users/{USER}/repos?type=owner&sort=updated", limit=10)
    events = paged(f"{API}/users/{USER}/events/public", limit=3)
    push_days=Counter(); pr=0; issues=0; pushes=0
    for e in events:
        t=e.get('type')
        day=(e.get('created_at') or '')[:10]
        if t=='PushEvent':
            pushes+=1
            push_days[day]+=len((e.get('payload') or {}).get('commits') or [])
        elif t=='PullRequestEvent': pr+=1
        elif t=='IssuesEvent': issues+=1
    recent = repos[:15]
    lines=[]
    lines.append("# CAIN Studio Engineering Activity (Auto-updated)")
    lines.append("")
    lines.append(f"Updated: {now}")
    lines.append("")
    lines.append("## Public snapshot (verified from GitHub API)")
    lines.append(f"- Public repos (recent page): {len(repos)} fetched (API paginated)")
    lines.append(f"- Recent public push events (sampled): {pushes}")
    lines.append(f"- Recent public PR events (sampled): {pr}")
    lines.append(f"- Recent public issue events (sampled): {issues}")
    lines.append("")
    lines.append("## Recently updated public repositories")
    for r in recent:
        lines.append(f"- [{r['name']}]({r['html_url']}) — {(r.get('description') or '').strip()[:100]} (updated {r.get('pushed_at','')[:10]})")
    lines.append("")
    lines.append("## Notes")
    lines.append("- This report shows **public GitHub API activity** only. It does not fabricate private contribution counts.")
    lines.append("- GitHub's official contribution graph counts commits on default branches (and other contribution types) attributed to the account email; it may look sparse when activity is concentrated on specific days or uses unlinked emails.")
    lines.append("- Private contribution visibility is a GitHub profile setting: Settings -> Public profile -> Contributions & activity -> include private contributions.")
    out="\n".join(lines)+"\n"
    path=os.environ.get("REPORT_PATH","REPORT.md")
    old=open(path).read() if os.path.exists(path) else ""
    if old==out:
        print("NO_CHANGE")
        return 0
    open(path,'w').write(out)
    print("UPDATED")
    return 0

if __name__=='__main__':
    try:
        raise SystemExit(main())
    except Exception as e:
        print("ERROR", e)
        # do not overwrite existing report with zeros
        raise
