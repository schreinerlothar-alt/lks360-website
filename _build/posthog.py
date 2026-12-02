"""PostHog-Besucherzählung ohne Cookies für lks360.com (ENTWURF Lothar 02.12.2026, nicht live).

Wird nach _build/ kopiert. einfuegen(root) setzt den Zählcode einmal vor </head> in jede .html-Datei, die ihn noch nicht hat.
Einstellungen: PostHog Cloud EU (eu.i.posthog.com), cookieless_mode "always" (keine Cookies, kein Browser-Speicher,
kein Cookie-Banner nötig), keine Sitzungsaufzeichnung, keine Personenprofile. Der Projektschlüssel (phc_…) ist ein
öffentlicher Webseiten-Schlüssel, kein Passwort.
Voraussetzung in PostHog: Settings > Project > Web analytics > „Enable cookieless tracking“ einschalten, sonst werden die
Ereignisse verworfen (PostHog-Doku „JavaScript web configuration“, cookieless_mode).
"""
from __future__ import annotations

from pathlib import Path

MARKE = "<!-- posthog-cookieless -->"
TOKEN = "phc_CmFHsx9fYfWPf2GTJdPUWfZGKDEZxLGVPhbn6rNzPR4T"
SNIPPET = MARKE + """
<script>
!function(t,e){var o,n,p,r;e.__SV||(window.posthog && window.posthog.__loaded)||(window.posthog=e,e._i=[],e.init=function(i,s,a){function g(t,e){var o=e.split(".");2==o.length&&(t=t[o[0]],e=o[1]),t[e]=function(){t.push([e].concat(Array.prototype.slice.call(arguments,0)))}}p||((p=t.createElement("script")).type="text/javascript",p.crossOrigin="anonymous",p.async=!0,p.src=s.api_host.replace(".i.posthog.com","-assets.i.posthog.com")+"/static/array.js",p.onerror=function(){p=null},(r=t.getElementsByTagName("script")[0]).parentNode.insertBefore(p,r));var u=e;for(void 0!==a?u=e[a]=[]:a="posthog",u.people=u.people||[],Object.defineProperty(u,"toString",{configurable:!0,enumerable:!0,writable:!0,value:function(t){var e="posthog";return"posthog"!==a&&(e+="."+a),t||(e+=" (stub)"),e}}),Object.defineProperty(u.people,"toString",{configurable:!0,enumerable:!0,writable:!0,value:function(){return u.toString(1)+".people (stub)"}}),o="init capture register register_once register_for_session unregister unregister_for_session getFeatureFlag getFeatureFlagResult isFeatureEnabled reloadFeatureFlags updateEarlyAccessFeatureEnrollment getEarlyAccessFeatures on onFeatureFlags onSessionId getSurveys getActiveMatchingSurveys renderSurvey canRenderSurvey getNextSurveyStep identify setPersonProperties group resetGroups setPersonPropertiesForFlags resetPersonPropertiesForFlags setGroupPropertiesForFlags resetGroupPropertiesForFlags reset get_distinct_id getGroups get_session_id get_session_replay_url alias set_config startSessionRecording stopSessionRecording sessionRecordingStarted captureException loadToolbar get_property getSessionProperty createPersonProfile opt_in_capturing opt_out_capturing has_opted_in_capturing has_opted_out_capturing clear_opt_in_out_capturing debug".split(" "),n=0;n<o.length;n++)g(u,o[n]);e._i.push([i,s,a])},e.__SV=1)}(document,window.posthog||[]);
posthog.init('""" + TOKEN + """', {api_host: 'https://eu.i.posthog.com', defaults: '2026-08-30', cookieless_mode: 'always', disable_session_recording: true, person_profiles: 'identified_only'});
</script>
<script>
/* Kontaktklicks je Einheit (Lothar 02.12.2026): Kanal, Lagernummer LKS-XX-NN, Seite; keine Besucherdaten */
(function(){
function nr(s){var m=(s||'').match(/LKS-[A-Z]{2}-\\d+/);return m?m[0]:null}
function einheit(h){var d='';try{d=decodeURIComponent(h)}catch(x){d=h}
var u=location.pathname.match(/\\/units\\/([a-z]{2})-(\\d+)-/);return nr(d)||(u?'LKS-'+u[1].toUpperCase()+'-'+u[2]:null)}
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[href]');if(!a||!window.posthog)return;
var h=a.getAttribute('href')||'',k=h.indexOf('mailto:')===0?'mail':h.indexOf('tel:')===0?'telefon':/wa\\.me|whatsapp/.test(h)?'whatsapp':null;
if(k)posthog.capture('kontakt_klick',{kanal:k,einheit:einheit(h),seite:location.pathname})},true);
document.addEventListener('submit',function(e){var f=e.target;if(f&&f.id==='mailform'&&window.posthog)
posthog.capture('kontakt_formular',{betreff:f.getAttribute('data-subject'),seite:location.pathname})},true);
})();
</script>
<!-- /posthog-cookieless -->
"""
# alte Fassung ohne Endmarke oder ältere Fassung mit Endmarke: wird beim nächsten Lauf durch SNIPPET ersetzt
import re as _re
_ALT = _re.compile(_re.escape(MARKE) + r"\n<script>.*?</script>\n(?:<script>.*?</script>\n)?(?:<!-- /posthog-cookieless -->\n)?", _re.S)


def einfuegen(root: Path) -> tuple[int, int]:
    """Gibt (neu eingefügt oder aktualisiert, schon aktuell) zurück. Dateien ohne </head> bleiben unverändert."""
    neu = schon = 0
    for p in Path(root).rglob("*.html"):
        if ".git" in p.parts or "_build" in p.parts:
            continue
        t = p.read_text(encoding="utf-8")
        if SNIPPET in t:
            schon += 1
            continue
        if MARKE in t:
            t2, n = _ALT.subn(lambda m: SNIPPET, t, count=1)
            if n == 1 and t2.count(MARKE) == 1:
                _schreiben(p, t2)
                neu += 1
            continue
        if "</head>" not in t:
            continue
        _schreiben(p, t.replace("</head>", SNIPPET + "</head>", 1))
        neu += 1
    return neu, schon


def _schreiben(p: Path, text: str) -> None:
    """Über Zwischendatei schreiben, bei kurzzeitiger Sperre (Virenscanner, Indexer, OneDrive) bis zu 5-mal wiederholen."""
    import os
    import time
    tmp = p.with_name(p.name + ".tmp_ph")
    for versuch in range(5):
        try:
            with open(tmp, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            os.replace(tmp, p)
            return
        except OSError:
            if versuch == 4:
                raise
            time.sleep(1 + versuch)
