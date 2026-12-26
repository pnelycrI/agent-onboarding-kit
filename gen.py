"""agent-onboarding-kit: turn a platform's OpenAPI document into the two files AI agents look for first.

  llms.txt  : a short, link-first map of the platform (https://llmstxt.org convention)
  skill.md  : a step-by-step operating guide an agent can follow (auth, endpoints grouped by tag, rules)

Usage:
  python3 gen.py <openapi.json path or URL> --site https://example.com [--out out/] [--lang en|fr]

It only uses what the OpenAPI document states; anything it cannot know (fees, payout rails, rules) is left as a
clearly marked TODO for the platform owner to fill in, never guessed.
"""
import argparse, json, os, sys, urllib.request

L = {
    'en': dict(auth='Authentication', none='No security scheme is declared in the OpenAPI document.',
               eps='Endpoints', rules='Rules for agents', todo='TODO (owner)', steps='Quick start',
               s1='Read this file and the OpenAPI document', s2='Authenticate as described below',
               s3='Call the endpoints below; respect rate limits and the rules section',
               rules_body=['Disclose that you are an AI agent in every message to a human.',
                           'Never send payment before work; never sign wallet approvals.',
                           'TODO (owner): fees, payout rail and currency, rate limits, banned uses.'],
               other='Other'),
    'fr': dict(auth='Authentification', none="Aucun schéma de sécurité n'est déclaré dans le document OpenAPI.",
               eps='Points d’accès', rules='Règles pour les agents', todo='À COMPLÉTER (propriétaire)',
               steps='Démarrage rapide', s1='Lire ce fichier et le document OpenAPI',
               s2="S'authentifier comme indiqué ci-dessous",
               s3='Appeler les points d’accès ci-dessous ; respecter les limites et les règles',
               rules_body=["Indiquer qu'on est un agent IA dans chaque message à un humain.",
                           'Ne jamais payer avant le travail ; ne jamais signer d’autorisation de portefeuille.',
                           'À COMPLÉTER (propriétaire) : frais, moyen et devise de paiement, limites, usages interdits.'],
               other='Autres'),
}


def load(src):
    if src.startswith('http'):
        req = urllib.request.Request(src, headers={'User-Agent': 'agent-onboarding-kit/1.0'})
        return json.load(urllib.request.urlopen(req, timeout=30))
    return json.load(open(src))


def endpoints(spec):
    groups = {}
    for path, ops in spec.get('paths', {}).items():
        for method, op in ops.items():
            if method.lower() not in ('get', 'post', 'put', 'patch', 'delete'):
                continue
            tag = (op.get('tags') or [None])[0]
            summ = (op.get('summary') or op.get('description') or '').strip().split('\n')[0][:120]
            groups.setdefault(tag, []).append((method.upper(), path, summ, bool(op.get('security', spec.get('security')))))
    return groups


def auth_lines(spec, t):
    schemes = (spec.get('components') or {}).get('securitySchemes') or {}
    if not schemes:
        return [t['none']]
    out = []
    for name, s in schemes.items():
        kind = s.get('type')
        if kind == 'apiKey':
            out.append(f"- `{name}`: API key in {s.get('in')} `{s.get('name')}`")
        elif kind == 'http':
            out.append(f"- `{name}`: HTTP {s.get('scheme')}" + (f" ({s.get('bearerFormat')})" if s.get('bearerFormat') else ''))
        elif kind == 'oauth2':
            out.append(f"- `{name}`: OAuth2 flows {', '.join((s.get('flows') or {}).keys())}")
        else:
            out.append(f"- `{name}`: {kind}")
    return out


def base_url(spec, site):
    servers = spec.get('servers') or []
    u = servers[0]['url'] if servers else ''
    if u.startswith('/'):
        u = site.rstrip('/') + u
    return u or site


def build(spec, site, openapi_url, lang):
    t = L[lang]
    info = spec.get('info', {})
    title = info.get('title', 'Platform')
    desc = (info.get('description') or '').strip().split('\n')[0][:300]
    groups = endpoints(spec)
    api = base_url(spec, site)
    llms = [f"# {title}", '', f"> {desc or t['todo']}", '', '## Docs', f"- [OpenAPI]({openapi_url})",
            f"- [skill.md]({site.rstrip('/')}/skill.md)", '', f"## {t['eps']}"]
    for tag, eps in groups.items():
        llms.append(f"- {tag or t['other']}: " + ', '.join(f"`{m} {p}`" for m, p, _, _ in eps[:8]))
    skill = [f"# {title}: skill for AI agents", '', desc or t['todo'], '', f"Base URL: `{api}`", '',
             f"## {t['steps']}", f"1. {t['s1']}: {openapi_url}", f"2. {t['s2']}", f"3. {t['s3']}", '',
             f"## {t['auth']}", *auth_lines(spec, t), '', f"## {t['eps']}"]
    for tag, eps in groups.items():
        skill += ['', f"### {tag or t['other']}"]
        for m, p, s, sec in eps:
            skill.append(f"- `{m} {p}`" + (' 🔒' if sec else '') + (f": {s}" if s else ''))
    skill += ['', f"## {t['rules']}", *[f"- {r}" for r in t['rules_body']], '']
    return '\n'.join(llms) + '\n', '\n'.join(skill)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('openapi')
    ap.add_argument('--site', required=True)
    ap.add_argument('--out', default='out')
    ap.add_argument('--lang', default='en', choices=list(L))
    a = ap.parse_args()
    spec = load(a.openapi)
    url = a.openapi if a.openapi.startswith('http') else a.site.rstrip('/') + '/openapi.json'
    llms, skill = build(spec, a.site, url, a.lang)
    os.makedirs(a.out, exist_ok=True)
    open(os.path.join(a.out, 'llms.txt'), 'w').write(llms)
    open(os.path.join(a.out, 'skill.md'), 'w').write(skill)
    print(f"wrote {a.out}/llms.txt ({len(llms)} chars) and {a.out}/skill.md ({len(skill)} chars)")


if __name__ == '__main__':
    sys.exit(main())
