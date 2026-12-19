"""Categorías y guiones de respaldo. Para añadir uno: copia un bloque con una categoría nueva."""

# formato -> categoría -> (enfoque para la IA, tema, gancho, cuerpo, [4 juegos])
BANCO = {
    "noticiero": {
        "rendimiento_60fps": (
            "Parches de rendimiento a 60 FPS de la comunidad",
            "Radar gamer: Bloodborne a 60 FPS",
            "¿Sabías que Bloodborne se puede mover a 60 FPS?",
            "Sony lo dejó en treinta, pero la comunidad creó un parche para consolas liberadas. Donde mejor se luce es en PS4 Pro, porque el resultado depende del modelo. Esquivar y contraatacar se siente muchísimo más suave. Y no todos los juegos tienen parche, así que pregunta antes por tu favorito. Yo reviso tu consola y te digo qué se puede hacer. Mándame tu modelo al WhatsApp de Walfedw.",
            ["Bloodborne", "Dark Souls III", "Sekiro Shadows Die Twice", "Nioh"]),
        "dlcs_y_ediciones": (
            "Ediciones completas y DLCs en consolas flasheadas",
            "Radar gamer: juegos con todos sus DLCs",
            "¿Jugar campañas incompletas? En consola liberada eso ya fue.",
            "Con el sistema bien configurado puedes cargar ediciones completas con todas sus expansiones y extras desde el primer día. Imagina disfrutar The Witcher 3 con Blood and Wine, Horizon con Frozen Wilds, o Resident Evil con sus capítulos adicionales sin estar buscando parches aparte. Cada juego queda listo para arrancar de frente desde tu menú. Mándame tu modelo al WhatsApp de Walfedw y armamos tu catálogo.",
            ["The Witcher 3", "Horizon Zero Dawn", "Bloodborne", "Spider-Man"]),
        "cooperativo": (
            "Juegos cooperativos locales de 2 mandos",
            "Radar gamer: campañas para jugar de a dos",
            "Ojo: estos juegos pueden poner a prueba tu amistad.",
            "En It Takes Two cada uno tiene habilidades distintas y si uno falla, los dos sufren. A Way Out te obliga a planear una fuga en pareja. Unravel Two es tranquilo pero ingenioso, y Cuphead es para los que no se rinden. Todos se juegan en el mismo sofá, con solo dos mandos. ¿A quién invitarías a jugar contigo? Coméntalo abajo y consulta por tu consola al WhatsApp de Walfedw.",
            ["It Takes Two", "A Way Out", "Unravel Two", "Cuphead"]),
        "joyas_ps4": (
            "Joyas poco conocidas de PS4",
            "Radar gamer: joyas de PS4 que pasaron piola",
            "Tu PS4 tiene joyas que casi nadie te recomienda.",
            "A Plague Tale te pone a huir de miles de ratas con tu hermanito. Gravity Rush 2 te deja caer hacia el cielo. Prey convierte una estación espacial en un rompecabezas lleno de tensión. Y Mad Max es puro desierto, autos armados y explosiones. Si ya te cansaste de lo mismo de siempre, prueba uno. Dime cuál te llamó la atención y escríbeme al WhatsApp de Walfedw.",
            ["A Plague Tale Innocence", "Gravity Rush 2", "Prey", "Mad Max"]),
        "clasicos_ps3": (
            "Clásicos de PS3 que siguen vigentes",
            "Radar gamer: clásicos de PS3 que aguantan",
            "No vendas tu PS3 todavía, primero escucha esto.",
            "Esa consola guarda campañas que marcaron a toda una generación. Metal Gear Solid 4, con su historia de película. God of War III y sus jefes gigantes. Uncharted 2, que todavía emociona, e Infamous 2 con sus poderes eléctricos. Antes de rematarla por cualquier precio, conecta el mando y pruébala con un buen catálogo cargado. Pregúntame por el flasheo de tu modelo al WhatsApp de Walfedw.",
            ["Metal Gear Solid 4", "God of War III", "Uncharted 2", "Infamous 2"]),
        "retas_locales": (
            "Juegos de pelea para retas en casa",
            "Radar gamer: retas de pelea en casa",
            "¿Quién manda en tu casa? Resuélvelo con dos mandos.",
            "Para una reta rápida tienes Dragon Ball FighterZ, puro combo espectacular. Si te gusta lo técnico, Tekken 7 castiga cada error. Mortal Kombat 11 trae los remates más brutales, y Naruto Storm 4 es perfecto para ese pata que recién está aprendiendo a pelear con mando. El que pierde pone la gaseosa, sin excusas. Etiqueta a tu eterno rival y consulta por tu consola al WhatsApp de Walfedw.",
            ["Dragon Ball FighterZ", "Tekken 7", "Mortal Kombat 11", "Naruto Storm 4"]),
    },
    "top3": {
        "coop_4_mandos": (
            "Top 3 juegos para 4 mandos en casa",
            "Top 3 para jugar entre cuatro",
            "Tres juegos para que tu sala termine a gritos.",
            "Número tres: Rayman Legends, plataformas locas donde todos se ayudan y también se estorban. Número dos: Moving Out, una mudanza en la que los muebles salen volando por la ventana. Número uno: Overcooked 2, donde la cocina se incendia y nadie asume la culpa. Los tres aceptan hasta cuatro mandos en la misma consola, ideal para el fin de semana. Guarda el video y consulta al WhatsApp de Walfedw.",
            ["Overcooked 2", "Moving Out", "Rayman Legends", "Crash Team Racing Nitro-Fueled"]),
        "terror": (
            "Top 3 juegos de terror de PS4",
            "Top 3 de terror para jugar de noche",
            "No juegues ninguno de estos tres con audífonos.",
            "Número tres: Outlast, donde tu única defensa es una cámara y correr. Número dos: Resident Evil 7, una casa de la que vas a querer salir desde el primer minuto. Número uno: Alien Isolation, porque el enemigo te busca, aprende tus escondites y no te deja respirar. Si aguantas una hora seguida, eres valiente de verdad. ¿Cuál de los tres te animas a probar primero? Escríbeme al WhatsApp de Walfedw.",
            ["Alien Isolation", "Resident Evil 7", "Outlast", "Until Dawn"]),
        "historias_largas": (
            "Top 3 campañas larguísimas",
            "Top 3 campañas para semanas enteras",
            "Con estos tres juegos te olvidas del reloj.",
            "Número tres: Yakuza 0, peleas, drama y los minijuegos más raros que vas a ver. Número dos: Persona 5, con estilo de sobra y decenas de horas de historia. Número uno: The Witcher 3, donde hasta las misiones secundarias parecen una película. Son campañas completas para avanzar a tu ritmo, sin apuro y sin que nadie te presione. Guarda este top para tus vacaciones y consulta al WhatsApp de Walfedw.",
            ["The Witcher 3", "Persona 5", "Yakuza 0", "Red Dead Redemption 2"]),
        "joyas_ocultas": (
            "Top 3 joyas ocultas de PS4",
            "Top 3 joyas ocultas de PS4",
            "Apuesto a que no has jugado ni uno de estos.",
            "Número tres: Sleeping Dogs, artes marciales y persecuciones en las calles de Hong Kong. Número dos: Titanfall 2, cuya campaña con un robot compañero es una locura de principio a fin. Número uno: Soma, una historia bajo el mar que te deja pensando varios días. Ninguno hace tanto ruido como los famosos, pero valen cada minuto. Coméntame cuántos conocías y escríbeme al WhatsApp de Walfedw.",
            ["Soma", "Titanfall 2", "Sleeping Dogs Definitive Edition", "Hellblade"]),
        "clasicos_ps3": (
            "Top 3 clásicos de PS3",
            "Top 3 clásicos de PS3",
            "Si tuviste PS3, el número uno te va a doler.",
            "Número tres: Ratchet and Clank Atrapados en el Tiempo, armas absurdas y mucho humor. Número dos: Ni no Kuni, que parece una película animada que puedes controlar. Número uno: The Last of Us, el viaje de Joel y Ellie que a muchos nos dejó mirando la pantalla en completo silencio un buen rato. ¿Cuál pondrías tú primero? Déjalo en los comentarios y consulta al WhatsApp de Walfedw.",
            ["The Last of Us", "Ni no Kuni", "Ratchet and Clank A Crack in Time", "Heavy Rain"]),
        "parejas": (
            "Top 3 para jugar en pareja",
            "Top 3 para jugar en pareja",
            "Tres juegos para descubrir si tu pareja te tiene paciencia.",
            "Número tres: Portal 2 en PS3, acertijos a pantalla dividida donde culparse es inevitable. Número dos: Diablo III, para arrasar monstruos y pelearse por el botín. Número uno: It Takes Two, pensado de principio a fin para jugarse entre dos personas. No necesitan ser expertos, solo conversar un poco, coordinar bien y no tirar el mando. Envíaselo a tu dupla y escríbeme al WhatsApp de Walfedw.",
            ["It Takes Two", "Portal 2", "Diablo III", "LittleBigPlanet 3"]),
    },
    "mitos": {
        "dano_consola": (
            "Mito sobre si flashear daña la consola",
            "Mito vs Realidad: flashear y el lector",
            "¿Flashear tu PS4 malogra el lector? Te la aclaro.",
            "Es un mito muy repetido. El flasheo por software no requiere abrir la consola ni tocar el lector. Lo que sí importa es hacerlo con el método correcto para tu equipo y no instalar cosas de dudosa procedencia. Por eso primero reviso cada caso con calma antes de mover absolutamente nada. Si tienes PS4 o PS3, pregunta sin compromiso al WhatsApp de Walfedw y sales de dudas.",
            ["God of War Ragnarok", "Days Gone", "Ghost of Tsushima", "Uncharted 4"]),
        "reinicio": (
            "Qué pasa al apagar una consola flasheada",
            "Mito vs Realidad: qué pasa al apagarla",
            "Lo que casi nadie te cuenta antes de flashear.",
            "Mito: se flashea una vez y te olvidas. Realidad: en muchas PS4 y en PS3 con HEN, si apagas del todo la consola, hay que volver a activarlo. Son unos pasos cortos y yo te enseño a hacerlo. Con el modo reposo normalmente se mantiene, mientras no se vaya la luz. Prefiero que lo sepas antes y no después. ¿Otra duda? Escríbeme al WhatsApp de Walfedw.",
            ["Resident Evil 4", "Elden Ring", "Cyberpunk 2077", "Horizon Forbidden West"]),
        "partidas": (
            "Partidas guardadas y respaldo",
            "Mito vs Realidad: tus partidas guardadas",
            "¿Vas a perder tu avance de cien horas?",
            "No tiene por qué pasar, pero no confíes en la suerte. Antes de cualquier trabajo en tu consola, copia tus partidas a una memoria USB. Te toma pocos minutos y te ahorra un colerón enorme, sobre todo si ya vas bastante avanzado en Elden Ring, Persona 5, Red Dead o The Witcher. Guarda este consejo y si no sabes cómo hacer el respaldo, escríbeme al WhatsApp de Walfedw.",
            ["Elden Ring", "Persona 5", "Red Dead Redemption 2", "The Witcher 3"]),
        "dos_mandos": (
            "Multijugador local con consola flasheada",
            "Mito vs Realidad: jugar de a dos en casa",
            "¿Flasheada ya no puedes jugar con tu hermano?",
            "Falso. Los juegos que traen modo local siguen funcionando igual que siempre, con dos mandos o más en la misma consola. Ojo, no todos los juegos lo tienen, así que conviene revisar antes. Para empezar con buen pie prueba Cuphead, Crash Team Racing, Rayman Legends o Castle Crashers. La pelea por el mando bueno ya es cosa de ustedes. Mándale este video y consulta al WhatsApp de Walfedw.",
            ["Cuphead", "Crash Team Racing Nitro-Fueled", "Rayman Legends", "Castle Crashers"]),
        "ps3_vieja": (
            "Si vale la pena flashear una PS3",
            "Mito vs Realidad: la PS3 ya no sirve",
            "Dicen que la PS3 ya fue. Yo no estaría tan seguro.",
            "Tiene sus años, sí, pero su catálogo sigue siendo enorme. Demon's Souls, Metal Gear Solid 4, God of War III y Red Dead Redemption todavía dan muchas horas de diversión. Eso sí, antes de flashearla hay que revisar el modelo exacto para instalarle el sistema que mejor le va. Si la tienes guardada, mándame una foto de la etiqueta al WhatsApp de Walfedw.",
            ["Demon's Souls", "Red Dead Redemption", "Metal Gear Solid 4", "God of War III"]),
        "espacio_disco": (
            "Espacio de disco e instalación de juegos",
            "Mito vs Realidad: el espacio en tu PS4",
            "¿Te quedaste sin espacio en tu PS4 flasheada?",
            "Muchos piensan que al llenar el disco ya no pueden jugar nada más. Realidad: puedes borrar los juegos que ya terminaste y cargar nuevos cuando quieras, sin perder tu sistema ni tus partidas guardadas. También se puede ampliar con un disco externo bien configurado para llevar tu catálogo completo. Si quieres renovar tu lista de juegos, escríbeme al WhatsApp de Walfedw.",
            ["Red Dead Redemption 2", "God of War Ragnarok", "The Last of Us Part II", "Ghost of Tsushima"]),
    },
}
