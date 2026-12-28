import yaml
from datetime import datetime
from collections import defaultdict

from common import _DIR_DATA

def generate_projects(sorting):
    statuses = {
        "active": "#93f33a",
        "napping": "#ffc940",
        "finished": "#AAAAAA",
        "archived": "#ff6b6b",
    }
    
    def get_col(status):
        return statuses.get(status, "#888888")

    def get_group(project):
        period = str(project['period']).replace("now", str(datetime.now().year))
        if "born" in sorting:
            return period.split("-", 1)[0]
        elif "updated" in sorting:
            return period.split("-", 1)[-1]
        elif "status" in sorting:
            return str(project['status'])
        else:
            return "all"

    def intro():
        return "explore some of the things i've made!"


    if sorting == "":
        sorting = "/born"
    
    sorting_methods = ["born", "updated", "status", "none"]
    tags = []
    for m in sorting_methods:
        col = 'style="color: var(--url-hover)"' if m in sorting else ""
        if m not in sorting:
            tag = f"<a href=/p/{m} {col}>[{m}]</a>"
        else:
            tag = f"&nbsp;<a href=/p/{m} {col}>{m}</a>&nbsp;"
        tags.append(tag)

    with open(_DIR_DATA + "/projects.yml", "r") as f:
        projects = yaml.safe_load(f)

    entries = defaultdict(list)
    for p in projects:
        desc = p['desc'].replace("\\n", "<br>")

        icon = f'<img class="icon" src="{p['icon']}" alt="">' if p.get('icon') else ""

        href = f'href="{p["url"]}"' if p.get('url') else ""
        title = f'<a {href} target="_blank">{p['title']} ↗</a>' if href else p['title']

        status = f'<span style="color: {get_col(p['status'])};">{p['status']}</span>'
        
        period = str(p['period'])
        period = period.replace("now", str(datetime.now().year))

        if "-" in period:
            y1, y2 = period.split("-")
            if y1 == y2:
                period = y1

        entry = f' \
            <div style="--col: {p['accent']}"> \
            <h3>{icon}{title}</h3> \
            <span class="desc">{desc}</span> \
            <div class="footer">{period} · {status}</div></div> \
        '
        entries[get_group(p)].append(entry)

    result = f'<p>{intro()}</p><p>sort by: {" ".join(tags)}</p>'

    if "status" in sorting:
        groups = sorted(entries.keys(), key=lambda x: list(statuses).index(x))
    else:
        groups = sorted(entries, reverse=True)
    for g in groups:
        result += f'<h2 class="pixel">{g}</h2><div class="projects-grid">{"".join(entries[g])}</div>'

    return result