#!/usr/bin/env python3
"""Make a JPods state site (JPodsOK.com, JPodsMA.com) from a static copy of its old WordPress site.

    python3 build.py          # reads site.json beside it: old domain, new domain, mirror folder

Bill, 2026-12-08: convert TulsaMobilityCompany.com to JPodsOK.com and BayStateSunWay.com to JPodsMA.com,
and leave WordPress, without losing content. One script for both; site.json says which site.
mirror/ holds every page and picture as WordPress rendered them (wget, plus each page and post by the address
WordPress lists). This script copies them to site/, the folder Hostinger serves, and takes out what only
WordPress could answer:
  - the ?p=123 short links, made into the page's own address;
  - links to the old domain, made into addresses on this site;
  - the WordPress plumbing (xmlrpc, wp-json, feeds, emoji script, log-in links, the comment form).
Every word and picture is kept. Run again after the copy is refreshed. Python standard library only.
"""
import json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CONF = json.load(open(os.path.join(HERE, 'site.json')))
SRC = os.path.join(HERE, 'mirror', CONF['mirror'])
OUT = os.path.join(HERE, 'site')
DOMAIN = CONF['domain']
OLD = r'https?://(?:www\.)?' + re.escape(CONF['old'])
# the sister sites' old domains, which now redirect: link to their new names directly
SISTERS = {'tulsamobilitycompany.com': 'https://jpodsok.com', 'baystatesunway.com': 'https://jpodsma.com',
            'arizonamobilitycompany.com': 'https://jpodsaz.com'}


def ids():
    """WordPress page and post ids to their paths, saved from its API when the copy was made."""
    out = {}
    for name in ('ids_pages.json', 'ids_posts.json'):
        for row in json.load(open(os.path.join(HERE, 'mirror', name))):
            out[str(row['id'])] = re.sub(OLD, '', row['link'])
    return out


def clean(html, paths):
    # ?p=123 short links (wget saved them as index.html%3Fp=123.html) become the page's own path
    html = re.sub(r'(?:\.\./)*index\.html%3Fp=(\d+)\.html', lambda m: paths.get(m.group(1), '/'), html)
    # WordPress plumbing in the head
    html = re.sub(r'<link[^>]+(?:EditURI|xmlrpc|wp-json|api\.w\.org|rel=["\']shortlink|application/rss\+xml|oembed)[^>]*>\s*', '', html)
    html = re.sub(r'<script[^>]*>\s*window\._wpemojiSettings.*?</script>\s*', '', html, flags=re.S)
    html = re.sub(r'<script[^>]+wp-emoji[^>]*></script>\s*', '', html)
    html = re.sub(r'<style[^>]*id=["\']wp-emoji-styles[^>]*>.*?</style>\s*', '', html, flags=re.S)
    # log-in, feed and comment links of the Meta widget; the comment form (nothing behind it now)
    html = re.sub(r'<li[^>]*>\s*<a[^>]+(?:wp-login\.php|/feed/|/comments/feed/|wordpress\.org)[^>]*>.*?</a>\s*</li>\s*', '', html, flags=re.S)
    html = re.sub(r'<div id="respond".*?</div><!-- #respond -->', '', html, flags=re.S)
    html = re.sub(r'<form[^>]+wp-comments-post\.php.*?</form>', '', html, flags=re.S)
    # the old domain: canonical and social links name the new one; other links stay on this site
    html = re.sub(r'(<link[^>]+rel=["\']canonical["\'][^>]+href=["\'])' + OLD, r'\1' + DOMAIN, html)
    html = re.sub(r'(<meta[^>]+content=["\'])' + OLD, r'\1' + DOMAIN, html)
    html = re.sub(OLD + r'(?=[/"\'])', '', html)
    html = re.sub(r'https?:\\/\\/(?:www\.)?' + re.escape(CONF['old']), '', html)   # the same, escaped in script JSON
    for old, new in SISTERS.items():
        html = re.sub(r'https?://(?:www\.)?' + re.escape(old), new, html)
    return html


def main():
    paths = ids()
    # site/ is the git repo Hostinger deploys (JPods/<repo>): empty it but keep .git and the README
    os.makedirs(OUT, exist_ok=True)
    for name in os.listdir(OUT):
        if name in ('.git', 'README.md'):
            continue
        path = os.path.join(OUT, name)
        shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
    pages = files = 0
    for dp, _, fs in os.walk(SRC):
        rel = os.path.relpath(dp, SRC)
        for f in fs:
            if re.match(r'index\.html\?p=\d+\.html$', f):
                continue   # the same page as its own address
            src, dst = os.path.join(dp, f), os.path.join(OUT, rel, f)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if f.endswith('.html'):
                with open(src, encoding='utf-8', errors='surrogateescape') as r, open(dst, 'w', encoding='utf-8', errors='surrogateescape') as w:
                    w.write(clean(r.read(), paths))
                pages += 1
            else:
                shutil.copyfile(src, dst)
                files += 1
    shutil.copyfile(os.path.join(HERE, 'htaccess'), os.path.join(OUT, '.htaccess'))
    # the tools that made it travel with it, so the repo alone can rebuild the site from a fresh copy
    os.makedirs(os.path.join(OUT, '_build'), exist_ok=True)
    for name in ('build.py', 'htaccess', 'site.json'):
        shutil.copyfile(os.path.join(HERE, name), os.path.join(OUT, '_build', name))
    for name in ('ids_pages.json', 'ids_posts.json'):
        shutil.copyfile(os.path.join(HERE, 'mirror', name), os.path.join(OUT, '_build', name))
    print(f'{pages} pages and {files} other files in site/')


if __name__ == '__main__':
    sys.exit(main())
