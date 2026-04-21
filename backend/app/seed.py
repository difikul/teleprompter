import json

from sqlalchemy.ext.asyncio import AsyncSession

from .models import Script, User, UserConfig


DEFAULT_SCRIPT_TITLE = "Vítejte"

DEFAULT_SCRIPT_CONTENT = """{{CUE: Úvod}}
Vítejte v Teleprompter aplikaci.

Toto je ukázkový text, který můžete nahradit vlastním scénářem. Stačí kliknout na tlačítko Upravit v horní liště a vložit svůj text.

[pauza — nadechni se]

{{CUE: Funkce}}
Teleprompter nabízí čtyři režimy scrollování. Manuální režim vám dává plnou kontrolu. Auto-scroll posouvá text konstantní rychlostí. Voice-activated scrolluje, dokud mluvíte, a zastaví se, když jste ticho. Word tracking sleduje vaši řeč a zvýrazňuje odpovídající slova.

[podívej se do kamery]

Funkce Mikrofon aktivuje rozpoznávání řeči přímo v prohlížeči. Aplikace sleduje, co říkáte, a zvýrazňuje odpovídající slova v textu. Když se odchýlíte od skriptu, teleprompter to detekuje a počká, až se vrátíte.

{{CUE: Tipy}}
Klikněte na libovolné slovo v textu pro přeskok na danou pozici. Použijte hranaté závorky pro inline hinty, které se zobrazí, ale rozpoznávání je ignoruje. Dvojité složené závorky vytvoří cue pointy pro rychlou navigaci.

[závěrečný pohled do kamery]

Hodně štěstí s vaším natáčením!"""


DEFAULT_CONFIG = {
    "speed": 2.0,
    "fontSize": 2.4,
    "focusPercent": 0.38,
    "mode": "manual",
    "sttLang": "cs-CZ",
    "isMirrored": False,
    "selectedAudioDeviceId": None,
}


async def seed_new_user(db: AsyncSession, user: User) -> Script:
    script = Script(user_id=user.id, title=DEFAULT_SCRIPT_TITLE, content=DEFAULT_SCRIPT_CONTENT)
    db.add(script)
    await db.flush()

    config = UserConfig(user_id=user.id, config=json.dumps(DEFAULT_CONFIG))
    db.add(config)

    user.last_script_id = script.id
    await db.flush()
    return script
