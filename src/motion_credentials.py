"""Curated training records copied from the public profile; no authenticity claim."""
import html
import re

CATALOG = [
  {
    "title": "Linux, infraestrutura e DevOps",
    "items": [
      {
        "title": "4Linux - 701 Linux Fundamentals",
        "url": "https://aia.4linux.com.br/pluginfile.php/1/tool_certificate/issues/1669678508/1367924847ER.pdf",
        "issuer": "4Linux"
      },
      {
        "title": "4Linux - 702 Linux Essentials",
        "url": "https://aia.4linux.com.br/pluginfile.php/1/tool_certificate/issues/1675391171/1810068390ER.pdf",
        "issuer": "4Linux"
      },
      {
        "title": "4Linux - 538 Containers Fundamentals",
        "url": "https://aia.4linux.com.br/pluginfile.php/1/tool_certificate/issues/1676249944/1781286897ER.pdf",
        "issuer": "4Linux"
      },
      {
        "title": "Docker para Desenvolvedores - com Docker Swarm e Kubernetes",
        "url": "https://www.udemy.com/certificate/UC-617eb56e-2a47-4315-ae81-f21d7c7c11d6/",
        "issuer": "Udemy"
      },
      {
        "title": "Computação em Nuvem AWS - 2019",
        "url": "https://www.udemy.com/certificate/UC-BQ9AEU2Z/",
        "issuer": "Udemy"
      }
    ]
  },
  {
    "title": "Programação, dados e versionamento",
    "items": [
      {
        "title": "Fundamentos da Programação",
        "url": "https://www.linkedin.com/learning/certificates/504f4d9f40072b744092bb6c2950823c9a445bd505361a698ef34e99055a8a36",
        "issuer": "LinkedIn Learning"
      },
      {
        "title": "SQL - MySQL do Básico ao avançado",
        "url": "https://www.udemy.com/certificate/UC-aa4e9467-d4f2-4b8a-86dd-a66195db4539/",
        "issuer": "Udemy"
      },
      {
        "title": "Dio - Primeiros passos com Git e Github",
        "url": "https://github.com/Harlocks/certificates/blob/main/certificates/Dio%20-%20Primeiros%20passos%20com%20Git%20e%20Github.pdf",
        "issuer": "DIO"
      }
    ]
  },
  {
    "title": "Segurança e redes",
    "items": [
      {
        "title": "Kali Linux - NMap (Hacking Pentest)",
        "url": "https://www.udemy.com/certificate/UC-e8b41492-3cd0-46c1-b856-0f735d019834/",
        "issuer": "Udemy"
      }
    ]
  }
]

PATTERNS = {
    "LinkedIn Learning": r"https://www\.linkedin\.com/learning/certificates/[a-f0-9]{64}",
    "4Linux": r"https://aia\.4linux\.com\.br/pluginfile\.php/1/tool_certificate/issues/[0-9]+/[A-Za-z0-9]+\.pdf",
    "Udemy": r"https://www\.udemy\.com/certificate/UC-[A-Za-z0-9-]+/",
    "DIO": r"https://github\.com/Harlocks/certificates/blob/main/certificates/[A-Za-z0-9%.-]+\.pdf",
}

def validate_catalog(catalog=CATALOG):
    seen=set()
    titles=set()
    for group in catalog:
        if not group["title"] or not group["items"]:
            raise ValueError("Empty credential category")
        for item in group["items"]:
            title,issuer,url=item["title"],item["issuer"],item["url"]
            if not title or title.casefold() in titles or url in seen:
                raise ValueError("Duplicate or empty credential")
            if issuer not in PATTERNS or not re.fullmatch(PATTERNS[issuer],url):
                raise ValueError("Unexpected certificate destination")
            titles.add(title.casefold())
            seen.add(url)
    return len(seen)

def markdown():
    count=validate_catalog()
    out=["## Formação e certificados", "", f"{count} registros de cursos e certificados provenientes do perfil original. Os links permitem consultar os documentos; a autenticidade e a validade não foram auditadas.", ""]
    for group in CATALOG:
        out += ["### "+group["title"], "", "| Curso | Instituição |", "| --- | --- |"]
        for item in group["items"]:
            out.append(f'| [{item["title"]}]({item["url"]}) | {item["issuer"]} |')
        out.append("")
    return "\n".join(out)

def webpage():
    count=validate_catalog()
    out=[f'<section class="credentials"><h2>Formação e certificados <span>{count}</span></h2><p>Registros do perfil original. Consulte os documentos pelos links; autenticidade e validade não auditadas.</p>']
    for group in CATALOG:
        out.append("<h3>"+html.escape(group["title"])+"</h3><ul>")
        for item in group["items"]:
            title,issuer,url=(html.escape(item[k],quote=True) for k in ("title","issuer","url"))
            out.append(f'<li><div><a href="{url}">{title}</a><small>{issuer}</small></div></li>')
        out.append("</ul>")
    out.append("</section>")
    return "".join(out)

CSS = ".credentials{margin:32px 0}.credentials h2 span{font-size:14px;font-weight:400;opacity:.7}.credentials h3{font-size:15px;margin:24px 0 8px}.credentials ul{list-style:none;margin:0;padding:0}.credentials li{padding:12px 0;border-bottom:1px solid color-mix(in srgb,CanvasText 14%,transparent)}.credentials a{color:inherit;text-underline-offset:3px;font-weight:600;overflow-wrap:anywhere}.credentials small{display:block;opacity:.75;margin-top:5px}.credentials a:focus-visible{outline:2px solid #e23d55;outline-offset:4px}"
