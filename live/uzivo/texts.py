"""The live page's words, in Latin, and the same in Cyrillic (names.cyrillic, the site's converter)."""
from __future__ import annotations

from functools import lru_cache

from .names import cyrillic

TEXT = {
    "title": "Skupština uživo: ko sada govori",
    # The tab's title and the description, what a search engine shows (26 Nov 2026, the maintainer: "Uradi sve po tvojim
    # preporukama"): what people type first ("skupstina uzivo": 367 times shown, 1 click), the site's name last.
    # The hook "Jutrić, Kafica, Skupštinica" stays the page's h1.
    "head_title": "Skupština uživo: prenos i ko sada govori · Za ili Protiv",
    "lead": "Prenos Narodne skupštine uživo: ko je sada za govornicom i koliko dugo, prepis i snimak svakog govora. Deo sajta Za ili Protiv.",
    "intro": "Ko upravo govori u Narodnoj skupštini i koliko dugo, čitano uživo iz potpisa u prenosu. Deo sajta",
    "intro_end": ": nezavisan, besplatan pregled svakog zakona i glasanja svakog poslanika.",
    "status_live": "Uživo",
    "status_break": "Pauza",  # in its place while a break is known
    "status_off": "Ne zaseda",
    "status_down": "Trenutno ne pratimo prenos",  # the site's copy while this service is down (page's `off`)
    "h1": "Za ili Protiv: Jutrić, Kafica, Skupštinica",
    "skip": "Preskoči na sadržaj",  # the site's own words for its skip link
    "title_tail": "Skupština uživo",  # after a speech's title in the tab
    "st_today": "Sednica danas u %1",
    "st_tomorrow": "Sednica sutra u %1",
    "st_day": "Sednica %1 u %2",
    "st_bell": "Obavesti me kad počne",
    "og_goes_on": "Skupština nastavlja sa radom %1",  # a pasted link and its picture, before the announced hour
    "og_sitting": "Skupština",
    "og_follow": "Uživo",  # on the announcement's picture, with a mark each
    "og_listen": "Slušanje",
    "og_mail": "Mejl",
    "og_live": "Uživo: ko govori, opomene, glasanja i snimak svakog govora",
    "parts": "Delovi dana",
    "speaks": "govori",
    "d_today": "Danas",
    "d_conv": "saziv",
    "d_turn": "{n}. put za govornicom",
    "d_total": "ukupno {t}",
    "d_rank": "{m}. po vremenu od {n} govornika",
    "d_conv_line": "{t} u {n} {w}",
    "next_fact": "Sledeća činjenica",
    "share_now": "Podeli ovaj trenutak",
    "sh_head": "Sada govori u Skupštini",
    "sh_already": "govori već",
    "sh_today": "danas ukupno {t} · {n}. put za govornicom",
    "sh_first": "prvi put danas za govornicom",
    "sh_note": "Čitano iz potpisa u prenosu, automatski; može da pogreši.",
    "sh_text": "%1 govori već %2 min u Skupštini (%3). Uživo:",  # filled by the script; digits survive Cyrillic
    "sh_done": "Slika je sačuvana, a tekst kopiran.",
    "h_most": "Najviše vremena za govornicom %1: %2, %3",
    "h_today": "danas",
    "h_share": "%1% vremena svih govornika",
    "h_more": "više nego svi govornici liste „%1“ zajedno (%2)",
    "n_turns": "govora",
    "n_people": "govornika",
    "said_now": "Šta govori · automatski prepis, kasni oko minut, može da pogreši",
    "said_all": "Ceo prepis dana",
    "said_link": "prepis",
    "said_title": "Automatski prepis dana",
    "said_lead": "Šta je ko rekao za govornicom, zapisano automatski sa zvuka prenosa, komad po komad dok "
                 "govor traje. Prepis greši u imenima, brojevima i na mestima gde se govornici smenjuju, pa nije "
                 "citat: za citat služe stenografske beleške Skupštine, koje sajt objavljuje kad stignu. Ništa nije "
                 "prepričano ni skraćeno.",
    "said_none": "Za ovaj dan još nema prepisa.",
    "said_unsigned": "Bez potpisa: predsedavajući ili sala · automatski prepis, može da pogreši",
    "said_nobody": "Bez potpisa: predsedavajući ili sala",
    "said_report": "Prijavi grešku u prepisu",
    "said_fix": "Prepis prvo objavimo, pa ispravljamo: poznate greške u pravopisu i imenima popravljamo po spisku, a "
                "grešku koju vidite možete da nam javite uz svaki govor. Ispravljamo kako je napisano, nikad šta je rečeno.",
    "said_back": "Nazad na „Ko sada govori“",
    "st_open": "Dan u karticama",
    "st_total": "ukupno vreme za govornicom",
    "st_most": "Najviše vremena za govornicom",
    "st_longest": "Najduži govor bez prekida",
    "st_often": "Najviše puta za govornicom",
    "st_times": "puta",
    "st_brief": "Dan ukratko",
    "st_brief_src": "Iz automatskog prepisa zvuka; može da pogreši, i nije citat.",
    "st_brief_src_notes": "Iz privremenih stenografskih beleški Skupštine; može da pogreši, i nije citat.",
    "st_item": "Završena %1. tačka dnevnog reda",
    "st_item_src": "Po stranici sednice na sajtu Skupštine.",
    "st_items_more": "Završene su i ove tačke",
    "st_measures": "Mere predsedavajućeg",
    "st_measures_src": "Izbrojano iz koraka dana, prepoznatih automatski sa zvuka prenosa: može da pogreši. Bez imena dok ih ne potvrde stenografske beleške.",
    "st_measure_other": "druge mere",
    "st_next": "Šta sledi",
    "st_day_page": "Ceo dan: svaki govor sa snimkom i automatskim prepisom",
    "st_end": "Ko su ljudi koji govore i kako glasaju?",
    "st_site": "Svaki zakon i svaki glas",
    "st_close": "Zatvori",
    "st_hint": "Dodir desno: dalje · levo: nazad",
    "so_far": "Dosad danas",
    "paused": "Sada niko nije za govornicom ili se ime ne vidi u potpisu.",
    "share_tall": "Uspravna slika za priču",
    "ag": "Dnevni red",
    "ag_done": "%1 od %2 tačaka gotovo",
    "ag_now": "u toku",
    "ag_next": "na redu",
    "ag_gotova": "gotova",
    "ag_site": "po sajtu Skupštine",
    "ag_said": "po rečima predsedavajućeg (automatski prepis)",
    "ag_said_short": "po rečima predsedavajućeg",
    "ag_note": "Dnevni red je sa sajta Skupštine. Tačka je gotova kad to napiše Skupština na stranici sednice ili kad "
               "predsedavajući pređe na sledeću; ovo drugo čitamo iz automatskog prepisa i može da pogreši.",
    "steps": "Šta se desilo danas",
    "steps_then": "Šta se desilo",
    "steps_rules": "Šta o ovom koraku kaže Poslovnik",
    "steps_said": "po rečima predsedavajućeg, prepoznato automatski sa zvuka prenosa i provereno uz dnevni red i sliku prenosa; i dalje može da pogreši",
    "steps_model": "iz automatskog prepisa zvuka prenosa; svaki korak počiva na rečenici iz prepisa, a i dalje može da pogreši",
    "sum_note_notes": "Iz privremenih stenografskih beleški Skupštine (neredigovanih i neautorizovanih): može da pogreši, i nije citat.",
    "sum_note": "Iz automatskog prepisa zvuka, ne iz stenograma: može da pogreši u imenima i brojevima, i nije citat. Kad Skupština objavi stenografske beleške, one su izvor.",
    "br_h": "Ukratko, do pauze",
    "br_resume": "Nastavak po najavi u %1",
    "br_measures": "Mere predsedavajućeg",
    "br_src": "Pasus je iz automatskog prepisa zvuka, ne iz stenograma: može da pogreši i nije citat. Glasanja se prikazuju samo kad se brojevi sabiraju. Mere broji program iz koraka dana, prepoznatih automatski. Kad Skupština objavi stenografske beleške, one su izvor.",
    "rz_src": "Tema ispod govora je iz automatskog prepisa tog govora, kad se govor završi: o čemu je govor, ne šta je rečeno. Rečenica iz koje se tema vidi mora da stoji u prepisu, a tema se još jednom proverava; može da pogreši i nije citat. Govor bez teme: nije prošla proveru ili je kraći od pola minuta. Zvaničan tekst je stenogram Skupštine.",
    "nt_res": "Sednica je nastavljena",
    "nt_res_body": "Pauza je gotova. Prenos uživo i ko sada govori u Skupštini.",
    "nt_sum": "Sažetak dana je spreman",
    "nt_sum_body": "Šta je Narodna skupština danas uradila i odlučila, ukratko. Iz automatskog prepisa.",
    "steps_site": "sajt Skupštine",
    "steps_published": "Reč po reč sa stranice sednice, pročitano do %1; Skupština piše posle događaja.",
    "dl_src": "automatski · može da pogreši",
    "dl_decision": "Odluka",
    "dl_more": "Ranije tog dana",
    "dl_recording": "sa snimka · automatski",
    "ag_src": "odakle je",
    "news": "Novo:",
    "news_page": "stranica poslanika",
    "coming": "Sledeća sednica",
    "coming_on": "Nastavak sednice",  # one already begun, when its page says it goes on (25 Nov 2026)
    "at": "u",
    "nx_in": "počinje za",
    "nx_soon": "Počinje uskoro",
    "nx_today": "Danas",
    "nx_tomorrow": "Sutra",
    "nx_day1": "dan",
    "nx_days": "dana",
    "nx_agenda": "Dnevni red",
    "nx_note": "Prenos će biti ovde čim sednica počne, a stranica se sama osvežava.",
    "add_home": "Mikrofon kao aplikacija",
    "add_home_sub": "Dodaj na početni ekran: ikonica pored ostalih, bez prodavnice.",
    "add_ios": "Na iPhone-u: dodirnite „Podeli“, pa „Dodaj na početni ekran“. Otvorena odatle, stranica može i da vas "
               "obavesti kad sednica počne.",
    "ml_kicker": "Sažetak dana na mejl",
    "ml_title": "Dan u Skupštini, u jednom mejlu",
    "ml_1": "šta je odlučeno",
    "ml_2": "ko je dobio opomenu",
    "ml_3": "ko je šta rekao",
    "ml_when": "Stiže kad se sednica završi.",
    "ml_sample": "Pogledaj primer",
    "ml_sample_top": "Primer: ovako izgleda mejl, sa poslednjim danom sednice. Sažetak je iz automatskog prepisa i može da pogreši.",
    "ml_sample_back": "Prijavi se na mikrofonu",
    "ml_label": "E-adresa",
    "ml_button": "Prijavi me",
    "ml_done": "Poslali smo ti mejl. Otvori ga i klikni na dugme „Da, prijavi me“: bez toga prijava ne važi. Odgovor na mejl je ne potvrđuje.",
    "ml_err": "Prijava nije uspela: proveri adresu i pokušaj ponovo malo kasnije.",
    "ml_fine": "Bez praćenja, odjava u svakom mejlu.",
    "ml_privacy": "Politika o privatnosti",
    "nt_on": "Obavesti me kad sednica počne",
    "nt_on_sub": "I kad se nastavi posle duge pauze i kad sažetak dana bude spreman.",
    "nt_how": "Obaveštenje, kome ga uključi: kad prenos počne, kad se sednica nastavi posle pauze duže od 20 minuta i kad sažetak dana bude spreman; kod nas ostaje samo adresa za njega.",
    "nt_off": "Isključi obaveštenja",
    "nt_blocked": "Obaveštenja za ovu stranicu su isključena u podešavanjima pregledača.",
    "nt_err": "Uključivanje nije uspelo; pokušajte ponovo malo kasnije.",
    "al_down": "Mikrofon ne radi",
    "al_down_body": "Sednica je u toku, a mikrofon.zailiprotiv.rs ne odgovara već %1 min.",
    "al_back": "Mikrofon ponovo radi",
    "al_back_body": "Nije odgovarao %1 min.",
    "nt_title": "Sednica je počela",
    "nt_body": "Prenos uživo i ko sada govori u Skupštini.",
    "app_name": "Mikrofon",
    "version": "Verzija",
    "sd_text": "Ko je koliko govorio u Skupštini:",
    "lists": "Vreme za govornicom po listama",
    "gt_head": "Preostalo vreme poslaničkih grupa",
    "nt_pill": "Obavesti me",
    "app_pill": "Dodaj kao aplikaciju",
    "listen_pill": "Slušaj",
    "listen_locked": "radi i sa zaključanim telefonom",  # under "Slušaj", on the pill itself (25 Nov 2026)
    "nt_resume": "Javi kad se nastavi",  # the bell in a break (25 Nov 2026, the maintainer's words, as the next four)
    "in_app": "Da ti javimo kad se nastavi, otvori stranu u pregledaču (meni ⋯).",
    "ml_today": "stiže kad se današnja sednica završi",
    "ml_soon": "današnji stiže kad bude gotov",
    "ml_next": "stiže posle sledećeg dana sednice",
    "ml_slim": "posle svake sednice",
    "ml_hide": "Ne prikazuj više",
    "ml_off": "Sažetak dana na mejl je sklonjen.",
    "ml_show": "Prikaži",
    "rules_word": "Poslovnik",
    "chair_word": "Predsedavajući",
    "reply_word": "Replika",
    "qt_auto": "automatski prepis",
    "gt_estimate": "gruba procena",
    "gt_said": "predsedavajući u %1: još %2",
    "rk_replika": "replika",
    "rk_povreda": "Povreda Poslovnika",  # the words approved for the day pages (26 Nov 2026)
    "rk_art": "čl.",  # "Povreda Poslovnika · čl. 27 i 107": the articles the speaker named
    "rk_and": "i",
    "gt_over": "preko za",
    "gt_none": "vreme je potrošeno",
    "gt_rules": "Šta kaže Poslovnik",
    "why_how": "Uz opomenu stoji razlog kad ga predsedavajući izgovori i kad je jedan od onih koje navodi član 109. Poslovnika (govor bez date reči, govor van teme, dobacivanje i drugi): pišemo ga svojim rečima, ne rečima iz prepisa. Kad se razlog ne čuje ili ih se čuje više, ne pišemo ga.",
    "rk_how": "Uz sat govornika stoji „/ 2 min“ kad iz prepisa čujemo da je replika ili povreda Poslovnika: obe najviše dva minuta (članovi 103. i 104. Poslovnika). Prepoznaje se automatski, po rečima predsedavajućeg ili govornika, i može da pogreši; za ostale govore vreme ne znamo.",
    "gt_how": "Preostalo vreme poslaničkih grupa je naša gruba procena, koja može da odstupi i za dvadesetak minuta; isto pravilo za svaku grupu: 5 sati ukupno, podeljeno prema broju poslanika (član 97. Poslovnika), i još 20 minuta za predsednika ili predstavnika grupe (član 96), a u pretresu u pojedinostima 15 (član 158). Grupe su liste sa spiska poslanika. Brojimo, od otvaranja pretresa, govore poslanika duže od dva minuta, dok govornika prepoznajemo; replike, ukazivanja na Poslovnik, predlagač i Vlada ne ulaze; replikom ili ukazivanjem smatramo i govor do tri minuta pred koji predsedavajući pita „po kom osnovu“. Kad predsedavajući, dajući reč, izgovori koliko je grupi ostalo, od tog trenutka brojimo od njegove cifre, a ona stoji ispod, sa satom kad je izgovorena. Ne znamo da li je postupak skraćen (tada je vreme upola kraće) ni da li je grupama dato više vremena; službeno vreme meri Skupština.",
    "no_list": "Vlada i gosti",
    "other_lists": "poslanici manjih lista i van grupa",
    "timeline": "Tok dana",
    "since": "govori od",
    # "O govorniku" (26 Nov 2026, the maintainer's choice C with D): the portrait opens a sheet of the speaker's offices
    "og_i": "i",
    "og_title": "O govorniku",
    "og_close": "Zatvori",
    "og_assembly": "U Skupštini",
    "og_committees": "Odbori",
    "og_delegations": "Delegacije",
    "og_none": "Bez funkcije, odbora i delegacije na sajtu Skupštine.",
    "og_source": "Sajt Skupštine, pročitano %1",
    "og_page": "Stranica poslanika",
    "og_item": "tačka %1",
    # the speaker's card while a recording plays (26 Nov 2026, the maintainer: "1 moze")
    "rc_na": "Na snimku",
    "rc_between": "Između govora",
    "rc_at": "u",
    "min": "min",
    "none": "Skupština sada ne zaseda ili prenos nije dostupan.",
    "not_listed": "ime iz potpisa; nije na spisku poslanika ovog sajta",
    "today": "Danas su govorili",
    "today_none": "Danas još niko nije prepoznat u prenosu.",
    "last_day": "Poslednji dan sednice",
    "from_recording": "Pročitano posle sednice sa celog snimka prenosa, istim pravilom za svakog govornika: govor "
                      "traje od prvog do poslednjeg kadra s imenom. Predsedavajući nema potpis i nije u spisku.",
    "recording": "snimak",
    "sp_go": "Pusti govor",  # a speech whose link was opened (deljenje.py), and the link's own words
    "sp_share": "podeli",
    "sp_copied": "link je kopiran",
    "sp_none": "Mesto ovog govora na snimku još nije poznato.",
    "sp_live": "Gledaj prenos uživo",
    "sp_where": "Narodna skupština",
    "sp_how": "Link ka podeljenom govoru jedini pušta sam: kad ga otvorite, prenos sa Jutjuba ili snimak iz arhive Skupštine učitava se i kreće od tog govora, ako pregledač to dozvoli; inače na klik.",
    "sp_title": "Govor u Skupštini, %1",
    "sp_title_name": "%1, govor u Skupštini, %2",
    "recording_title": "Na snimku prenosa, od mesta gde je govor počeo",
    "checked": "provereno pre",
    "s": "s",
    "how_title": "Kako ovo radi",
    "how_word": "Kako računamo",  # the site's words for its method page, beside what a model wrote (28 Nov 2026)
    "how": "Ime čitamo automatski iz potpisa ispod govornika u prenosu Skupštine, s jednim kadrom na oko pet "
           "sekundi, isto za svakog govornika. Ime poredimo sa spiskom poslanika ovog sajta; ime kog na spisku "
           "nema prikazujemo samo kad je jasno pročitano. Govor traje dok se u potpisu vidi isto ime, a završava "
           "se kad se pojavi drugo ime ili kad se 25 sekundi ne vidi nijedno. Prenos kasni za salom 15 do 25 "
           "sekundi, a automatsko čitanje može da pogreši. Mesto na snimku je mesto gde se ime prvi put pojavilo, "
           "oko pet sekundi ranije. Spisak poslednjeg dana sednice ostaje dok sledeće zasedanje ne počne.",
    "play_day": "Pusti snimak dana",
    "listen_day": "Slušaj samo zvuk",
    "listen_note": "Slušaj samo zvuk: radi i sa zaključanim ekranom.",  # the maintainer's words (29 Nov 2026): "Zvuk" alone could be the video's
    "part": "Deo",
    "yt_note": "Klik učitava plejer sa Jutjuba (Gugl). Dok ne kliknete, sa Jutjuba se ništa ne učitava.",
    "yt_live_note": "Prenos sa Jutjuba (Gugl) učitava se tek na klik, bez kolačića.",
    "play_live": "Gledaj prenos",
    "og_still": "Skupština uživo",
    "og_still_line": "Ko govori, šta se dešava i snimak svakog govora",
    "fx_where": "iz Skupštine",
    "listen_live": "Slušaj samo zvuk",
    "listen_live_note": "Samo zvuk je naš: svira i kad je ekran zaključan, i kasni oko pola minuta za prenosom.",
    "presides": "Predsedava",
    "pr_how": "Kad prenos ne prikazuje ime, govornika prepoznajemo po rečima predsedavajućeg („Reč ima“) ili po glasu, a ko predsedava po glasu: automatski, i može da pogreši.",
    "by_found": "prepoznavanje govornika može da pogreši",
    "by_short_glas": "po glasu",
    "by_short_prepis": "po rečima predsedavajućeg",
    "cc_note": "Automatski prepis: kasni i može da greši, nije citat.",
    "mini_x": "Vrati snimak na njegovo mesto",
    "archive_how": "Snimak iz arhive Skupštine (Videonet) učitava se tek na klik.",
    # with "Danas u Skupštini" only (2 Dec 2026, the sentence proposed in IZUZETAK.md for principle 5's exception)
    "dsk_how": ("Sednice odbora, javna slušanja i konferencije za novinare puštamo iz Videonetovog prenosa, a posle njih "
                "snimak iz njegove arhive, tek kad pritisnete „Gledaj“ ili „Snimak“; do tada strana ništa ne učitava od njih. "
                "Pregledaču koji sam ne pušta takav prenos šaljemo program za puštanje (hls.js) sa našeg sajta."),  # in the fold; under the player only the sound's line (29 Nov 2026)
    "counted": "Bez kolačića; posete se samo broje (Cloudflare Web Analytics, bez praćenja pojedinaca)",
    "uses_counter": "Brojač sajta",  # in the footer a link to what is counted (the method page)
    "uses_counted": "zbraja po danu koliko je puta stranica otvorena, koliko dugo je gledana i šta je "
                    "na njoj pritisnuto; bez oznake uređaja i bez ičega o tome ko je to bio",
    "quiz_lead": "Kviz o Skupštini: {n} pitanja iz brojki i beleški sajta Za ili Protiv. Pogodite, pa vidite koliko "
                 "ste blizu.",
    "question": "Pitanje",
    "questions": "Pitanja",
    "right_is": "Tačno je",
    "next_q": "Sledeće pitanje",
    "see_result": "Vidi rezultat",
    "result": "Rezultat",
    "share": "Podeli rezultat",
    "again": "Igraj ponovo",
    "copied": "Tekst i link su kopirani.",
    "share_text": "Moj rezultat u kvizu o Skupštini:",
    "share_end": "Za ili Protiv, „Ko sada govori“.",
    "answer": "Odgovor",
    "yes": "Tačno!",
    "no": "Nije.",
    "how_counted": "Kako je izračunato",
    "score": "Pogođeno",
    "of": "od",
    "q_all": "Sve tačno! Skupštinu pratite pažljivije od većine.",
    "q_some": "Brojke iznenade i one koji prate sednice. Svaka je na sajtu, s pravilom kako je izračunata.",
    "q_none": "Ništa? Zato i postoji ovaj sajt: sve brojke su tamo, s pravilom kako su izračunate.",
    "know": "Da li ste znali",
    "facts_note": "Brojevi su iz dokumenata Skupštine, izračunati istim pravilom kao na stranicama na koje vode.",
    "home": "Svi zakoni i glasanja poslanika",
    "o_votes": "Konačna glasanja o zakonima:",
    "v_za": "za",
    "v_protiv": "protiv",
    "v_uzdrzan": "uzdržan",
    "o_new": "Novi poslanik u ovom sazivu",
    "o_more": "Svi glasovi i govori na Za ili Protiv",
    "rules_cta": "Sednica po Poslovniku",
    "rules_sub": "šta znače kvorum, pauza, pretres, glasanje, replika i opomena, iz teksta Poslovnika Skupštine",
    "support_cta": "Podrži sajt",
    "support_sub": "besplatan je i bez reklama; uplata skeniranjem koda u aplikaciji banke",
    "site_cta": "Svaki zakon od 2012. i kako je glasao svaki poslanik",
    "totals": "Ko je koliko govorio",
    "totals_more": "Ostali govornici",
    "day_page": "Ceo dan na sajtu: svaki govor sa snimkom i linkom za deljenje",
    "conv_page": "Ko koliko govori u celom sazivu",
    "all_turns": "Svi govori, redom",
    "turns_earlier": "Raniji govori",
    "speeches_1": "govor",
    "speeches_n": "govora",
    "script": "Ћирилица",
}


# The site's mark (the chamber as one arc, "za" blue and "protiv" orange), and this page's own beside it: a microphone
# drawn the same way, its capsule in the one colour and its cradle and stand in the other (19 Nov 2026).

MONTHS = ("januar", "februar", "mart", "april", "maj", "jun", "jul", "avgust", "septembar", "oktobar", "novembar",
          "decembar")
MONTHS_OF = ("januara", "februara", "marta", "aprila", "maja", "juna", "jula", "avgusta", "septembra", "oktobra",
             "novembra", "decembra")
WEEKDAYS = ("ponedeljak", "utorak", "sreda", "četvrtak", "petak", "subota", "nedelja")


def _fill(text: str, *values) -> str:
    """A text with %1, %2… filled in (the marks survive Cyrillic, which braces' names would not)."""
    for i, v in enumerate(values, 1):
        text = text.replace(f"%{i}", str(v), 1)
    return text


@lru_cache(maxsize=None)
def _t(key: str, cyr: bool) -> str:
    """A text of the page in either script (converted once: the page asks for some 280 of them each time)."""
    return cyrillic(TEXT[key]) if cyr else TEXT[key]


def _name(s: str, cyr: bool) -> str:
    return cyrillic(s) if cyr else s
