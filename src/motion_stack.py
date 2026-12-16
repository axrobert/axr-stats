"""Curated technical stack; original PNG artwork and accessible text."""
import html
import re

CATALOG = [
  {
    "title": "Infraestrutura e automação",
    "items": [
      {
        "name": "Linux",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/Linux%20-%20V3.png?raw=true"
      },
      {
        "name": "Bash",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/Bash%20-%20V3.png?raw=true"
      },
      {
        "name": "Docker",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/Docker%20-%20V3.png?raw=true"
      },
      {
        "name": "Kubernetes",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/Kubernetes%20-%20V3.png?raw=true"
      }
    ]
  },
  {
    "title": "Desenvolvimento",
    "items": [
      {
        "name": "C",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/C%20-%20V3.png?raw=true"
      },
      {
        "name": "Python",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/Python%20-%20V3.png?raw=true"
      },
      {
        "name": "Javascript",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/Javascript%20-%20V3.png?raw=true"
      },
      {
        "name": "HTML5",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/HTML%205%20-%20V3.png?raw=true"
      },
      {
        "name": "CSS3",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/CSS%203%20-%20V3.png?raw=true"
      }
    ]
  },
  {
    "title": "Dados e configuração",
    "items": [
      {
        "name": "SQL",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/SQL%20-%20V3.png?raw=true"
      },
      {
        "name": "MySQL",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/MySQL%20-%20V3.png?raw=true"
      },
      {
        "name": "YAML",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/YAML%20-%20V3.png?raw=true"
      },
      {
        "name": "JSON",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/JSON%20%20-%20V3.png?raw=true"
      }
    ]
  },
  {
    "title": "Ferramentas e design",
    "items": [
      {
        "name": "Git",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/Git%20-%20V3.png?raw=true"
      },
      {
        "name": "Github",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/Github%20-%20V3.png?raw=true"
      },
      {
        "name": "Markdown",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/Markdown%20-%20V3.png?raw=true"
      },
      {
        "name": "Figma",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/Figma%20-%20V3.png?raw=true"
      }
    ]
  },
  {
    "title": "Sistemas operacionais",
    "items": [
      {
        "name": "Arch Linux",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/Arch%20Linux%20-%20V3.png?raw=true"
      },
      {
        "name": "Debian",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/Debian%20-%20V3.png?raw=true"
      },
      {
        "name": "CentOS",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/CentOS%20-%20V3.png?raw=true"
      },
      {
        "name": "Redhat",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/RedHat%20-%20V3.png?raw=true"
      },
      {
        "name": "Ubuntu",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/Ubuntu%20-%20V3.png?raw=true"
      },
      {
        "name": "MacOS Sonoma",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/MacOS%20Sonoma%20-%20V3.png?raw=true"
      },
      {
        "name": "Windows 10",
        "url": "https://github.com/Harlocks/design/blob/main/assets/figma/stacks/v3/Win10%20-%20V3.png?raw=true"
      }
    ]
  }
]

def validate_catalog(catalog=CATALOG):
    seen=set()
    for group in catalog:
        if not group["title"] or not group["items"]:
            raise ValueError("Empty stack category")
        for item in group["items"]:
            name,url=item["name"],item["url"]
            if not name or name.casefold() in seen:
                raise ValueError("Duplicate or empty technology")
            if not re.fullmatch(r"https://github\.com/Harlocks/design/blob/main/assets/figma/stacks/v3/[A-Za-z0-9%.-]+\.png\?raw=true",url):
                raise ValueError("Unexpected icon URL")
            seen.add(name.casefold())
    return len(seen)

def markdown():
    count=validate_catalog()
    out=["## Stack técnica", "", f"{count} tecnologias declaradas no perfil, organizadas por finalidade. Não são níveis de domínio ou métricas de uso.", ""]
    for group in CATALOG:
        out += ["### "+group["title"], "", " ".join(f'<img src="{html.escape(i["url"],quote=True)}" width="46" alt="{html.escape(i["name"],quote=True)}" title="{html.escape(i["name"],quote=True)}">' for i in group["items"]), "", " · ".join(i["name"] for i in group["items"]), ""]
    return "\n".join(out)

def webpage():
    validate_catalog()
    out=['<section class="technical-stack"><h2>Stack técnica</h2><p>Tecnologias declaradas no perfil; não indicam proficiência.</p>']
    for group in CATALOG:
        out.append("<h3>"+html.escape(group["title"])+"</h3><ul>")
        for item in group["items"]:
            name=html.escape(item["name"],quote=True)
            url=html.escape(item["url"],quote=True)
            out.append(f'<li><img loading="lazy" width="46" height="46" src="{url}" alt=""><span>{name}</span></li>')
        out.append("</ul>")
    out.append("</section>")
    return "".join(out)

CSS = ".technical-stack h3{font-size:15px;margin:22px 0 8px}.technical-stack ul{display:grid;grid-template-columns:repeat(auto-fit,minmax(96px,1fr));gap:10px;list-style:none;padding:0}.technical-stack li{display:flex;flex-direction:column;align-items:center;text-align:center;font-size:12px;gap:5px}.technical-stack li img{width:46px;height:46px;object-fit:contain;margin:0}"
