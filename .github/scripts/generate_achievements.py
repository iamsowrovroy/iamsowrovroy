import json
import os
import urllib.request
import xml.sax.saxutils as xml

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "iamsowrovroy")
TOKEN = os.environ["GITHUB_TOKEN"]

def request(url, data=None):
    headers = {"Accept": "application/vnd.github+json", "Authorization": f"Bearer {TOKEN}", "X-GitHub-Api-Version": "2022-11-28"}
    body = None if data is None else json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)

profile = request(f"https://api.github.com/users/{USER}")
repos = []
for page in range(1, 11):
    batch = request(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}&type=owner")
    repos.extend(batch)
    if len(batch) < 100:
        break

stars = sum(r.get("stargazers_count", 0) for r in repos if not r.get("fork"))
query = """query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
    }
  }
}"""
gql = request("https://api.github.com/graphql", {"query": query, "variables": {"login": USER}})
if gql.get("errors"):
    raise RuntimeError("GitHub GraphQL request failed: " + str(gql["errors"]))
user_data = (gql.get("data") or {}).get("user") or {}
contrib = user_data.get("contributionsCollection") or {}

def level(value, thresholds):
    return sum(1 for threshold in thresholds if value >= threshold)

metrics = [
    ("PUBLIC REPOSITORIES", profile.get("public_repos", 0), [1, 5, 10, 25, 50]),
    ("STARS EARNED", stars, [1, 5, 10, 25, 50]),
    ("FOLLOWERS", profile.get("followers", 0), [1, 5, 10, 25, 50]),
    ("COMMITS THIS YEAR", contrib.get("totalCommitContributions", 0), [1, 25, 100, 250, 500]),
    ("PULL REQUESTS", contrib.get("totalPullRequestContributions", 0), [1, 5, 10, 25, 50]),
    ("ISSUES", contrib.get("totalIssueContributions", 0), [1, 5, 10, 25, 50]),
]

def esc(value):
    return xml.escape(str(value))

parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="228" viewBox="0 0 1000 228" role="img" aria-label="Dynamic GitHub achievements for {esc(USER)}">']
parts.append('<rect width="1000" height="228" rx="18" fill="#061426"/>')
parts.append('<text x="28" y="35" fill="#00D9FF" font-family="Arial,sans-serif" font-size="19" font-weight="700">GITHUB ACHIEVEMENTS</text>')
parts.append(f'<text x="972" y="35" text-anchor="end" fill="#9FB3C8" font-family="Arial,sans-serif" font-size="12">Updated automatically • @{esc(USER)}</text>')
for i, (label, value, thresholds) in enumerate(metrics):
    col, row = i % 3, i // 3
    x, y = 24 + col * 322, 54 + row * 82
    rank = level(int(value or 0), thresholds)
    tier = ["STARTER", "BRONZE", "SILVER", "GOLD", "PLATINUM", "DIAMOND"][rank]
    parts.append(f'<rect x="{x}" y="{y}" width="306" height="70" rx="11" fill="#0D223B" stroke="#1677FF" stroke-opacity=".55"/>')
    parts.append(f'<text x="{x+15}" y="{y+20}" fill="#9FB3C8" font-family="Arial,sans-serif" font-size="10" font-weight="700">{esc(label)}</text>')
    parts.append(f'<text x="{x+15}" y="{y+49}" fill="#FFFFFF" font-family="Arial,sans-serif" font-size="25" font-weight="700">{int(value or 0):,}</text>')
    parts.append(f'<text x="{x+290}" y="{y+47}" text-anchor="end" fill="#00D9FF" font-family="Arial,sans-serif" font-size="11" font-weight="700">{tier}</text>')
parts.append('</svg>')
os.makedirs("dist", exist_ok=True)
with open("dist/github-achievements.svg", "w", encoding="utf-8") as f:
    f.write("\n".join(parts))
