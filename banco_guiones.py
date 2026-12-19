"""Banco de guiones enfocado 100% en beneficios de flasheo (GoldHEN/HEN) e instalación de juegos."""

# formato -> categoría -> (enfoque para la IA, tema, gancho, cuerpo, [4 juegos])
BANCO = {
    "noticiero": {
        "que_significa_flashear": (
            "Qué significa tener una consola flasheada hoy",
            "Radar gamer: lo mejor de tener tu consola liberada",
            "¿Qué ganas realmente al flashear tu PS4 o PS3?",
            "Significa tener tus juegos favoritos listos en el menú principal, sin depender de discos rayados ni cambiar de caja cada rato. Enciendes tu consola, eliges qué jugar y entras de frente a campañas completas, ediciones con todos sus DLCs y clásicos que ya casi no se consiguen. Todo ordenado y listo para disfrutar solo o con amigos en casa. Escríbeme tu modelo al WhatsApp de Walfedw y te digo qué opciones tienes.",
            ["God of War Ragnarok", "Red Dead Redemption 2", "The Witcher 3", "Spider-Man"]),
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
            "Dos mandos, un sofá y horas de vicio sin parar.",
            "En It Takes Two cada uno tiene habilidades distintas y la coordinación lo es todo. A Way Out te mete en una fuga llena de acción en pareja. Unravel Two es ingenioso y entretenido, y Cuphead es puro reto para no rendirse. Todos se juegan en la misma consola, listos para disfrutar en casa el fin de semana. Escríbeme al WhatsApp de Walfedw y te los dejo instalados.",
            ["It Takes Two", "A Way Out", "Unravel Two", "Cuphead"]),
        "clasicos_ps3": (
            "Clásicos de PS3 que siguen vigentes",
            "Radar gamer: tu PS3 tiene segunda vida",
            "No vendas tu PS3, conviértela en una máquina de clásicos.",
            "Esa consola guarda campañas que marcaron a toda una generación. Metal Gear Solid 4 con su historia de película, God of War III y sus jefes gigantes, Uncharted 2 e Infamous 2 con poderes eléctricos. Con el sistema HEN instalado vuelves a disfrutar todo su catálogo desde el disco duro sin depender del lector. Pregúntame por tu modelo al WhatsApp de Walfedw.",
            ["Metal Gear Solid 4", "God of War III", "Uncharted 2", "Infamous 2"]),
        "retas_locales": (
            "Juegos de pelea para retas en casa",
            "Radar gamer: arma las retas en tu sala",
            "¿Quién manda en tu casa? Resuélvelo con dos mandos.",
            "Para una reta rápida tienes Dragon Ball FighterZ, puro combo espectacular. Si te gusta lo técnico, Tekken 7 castiga cada error. Mortal Kombat 11 trae los remates más brutales, y Naruto Storm 4 es perfecto para jugar con cualquier pata. Todo listo en el menú de tu consola para arrancar al instante. Consulta por tu catálogo al WhatsApp de Walfedw.",
            ["Dragon Ball FighterZ", "Tekken 7", "Mortal Kombat 11", "Naruto Storm 4"]),
    },
    "top3": {
        "coop_4_mandos": (
            "Top 3 juegos para 4 mandos en casa",
            "Top 3 para jugar entre cuatro",
            "Tres juegos para que tu sala termine a gritos.",
            "Número tres: Rayman Legends, plataformas locas donde todos se ayudan y también se estorban. Número dos: Moving Out, una mudanza donde los muebles salen volando. Número uno: Overcooked 2, donde la cocina se incendia y nadie asume la culpa. Los tres aceptan hasta cuatro mandos en la misma consola. Guarda el video y consulta al WhatsApp de Walfedw.",
            ["Overcooked 2", "Moving Out", "Rayman Legends", "Crash Team Racing Nitro-Fueled"]),
        "terror": (
            "Top 3 juegos de terror de PS4",
            "Top 3 de terror para jugar de noche",
            "No juegues ninguno de estos tres con audífonos.",
            "Número tres: Outlast, donde tu única defensa es una cámara y correr. Número dos: Resident Evil 7, una casa de la que vas a querer salir desde el primer minuto. Número uno: Alien Isolation, porque el enemigo aprende tus escondites y no te deja respirar. ¿Cuál de los tres te animas a probar primero? Escríbeme al WhatsApp de Walfedw.",
            ["Alien Isolation", "Resident Evil 7", "Outlast", "Until Dawn"]),
        "historias_largas": (
            "Top 3 campañas larguísimas",
            "Top 3 campañas para semanas enteras",
            "Con estos tres juegos te olvidas del reloj.",
            "Número tres: Yakuza 0, peleas, drama y los minijuegos más raros que vas a ver. Número dos: Persona 5, con estilo de sobra y decenas de horas de historia. Número uno: The Witcher 3, donde hasta las misiones secundarias parecen una película. Son campañas completas para avanzar a tu ritmo. Guarda este top y consulta al WhatsApp de Walfedw.",
            ["The Witcher 3", "Persona 5", "Yakuza 0", "Red Dead Redemption 2"]),
        "joyas_ocultas": (
            "Top 3 joyas ocultas de PS4",
            "Top 3 joyas ocultas de PS4",
            "Apuesto a que no has jugado ni uno de estos.",
            "Número tres: Sleeping Dogs, artes marciales y persecuciones en Hong Kong. Número dos: Titanfall 2, cuya campaña es una locura de principio a fin. Número uno: Soma, una historia bajo el mar que te deja pensando varios días. Ninguno hace tanto ruido como los famosos, pero valen cada minuto. Escríbeme al WhatsApp de Walfedw.",
            ["Soma", "Titanfall 2", "Sleeping Dogs Definitive Edition", "Hellblade"]),
        "clasicos_ps3": (
            "Top 3 clásicos de PS3",
            "Top 3 clásicos de PS3",
            "Si tuviste PS3, el número uno te va a doler.",
            "Número tres: Ratchet and Clank Atrapados en el Tiempo, armas absurdas y mucho humor. Número dos: Ni no Kuni, que parece una película animada que puedes controlar. Número uno: The Last of Us, el viaje de Joel y Ellie que marcó una generación. ¿Cuál pondrías tú primero? Consulta al WhatsApp de Walfedw.",
            ["The Last of Us", "Ni no Kuni", "Ratchet and Clank A Crack in Time", "Heavy Rain"]),
        "parejas": (
            "Top 3 para jugar en pareja",
            "Top 3 para jugar en pareja",
            "Tres juegos para pasarla increíble de a dos.",
            "Número tres: Portal 2 en PS3, acertijos a pantalla dividida llenos de humor. Número dos: Diablo III, para arrasar monstruos y repartirse el botín. Número uno: It Takes Two, pensado de principio a fin para jugarse entre dos personas. No necesitan ser expertos, solo coordinar y divertirse. Envíaselo a tu dupla y escríbeme al WhatsApp de Walfedw.",
            ["It Takes Two", "Portal 2", "Diablo III", "LittleBigPlanet 3"]),
    },
    "mitos": {
        "dano_consola": (
            "Flasheo limpio por software",
            "Mito vs Realidad: flasheo sin abrir tu consola",
            "¿Para flashear tu PS4 hay que abrirla? Para nada.",
            "El flasheo se hace por software, sin abrir la consola ni tocar una sola pieza interna. Tu lector sigue igual y tu equipo queda configurado con GoldHEN en PS4 o HEN en PS3, listo para cargar tus juegos directamente desde el menú. Si quieres saber si tu versión es compatible, mándame un mensaje al WhatsApp de Walfedw.",
            ["God of War Ragnarok", "Days Gone", "Ghost of Tsushima", "Uncharted 4"]),
        "reinicio": (
            "Qué tan fácil es activar GoldHEN o HEN",
            "Mito vs Realidad: usar tu consola flasheada",
            "Usar una consola flasheada es más fácil de lo que crees.",
            "En modo reposo se mantiene lista para jugar al instante. Y si un día la apagas por completo, solo vuelves a activar GoldHEN o HEN en segundos y ya tienes todo tu catálogo disponible otra vez. Yo te dejo todo configurado y te muestro lo simple que es. Escríbeme al WhatsApp de Walfedw si tienes dudas.",
            ["Resident Evil 4", "Elden Ring", "Cyberpunk 2077", "Horizon Forbidden West"]),
        "catalogo_personal": (
            "Tú eliges exactamente qué juegos instalar",
            "Mito vs Realidad: tu catálogo a medida",
            "¿En una consola flasheada vienen juegos que ni te gustan?",
            "Falso cuando lo armas a tu gusto. Tú eliges exactamente la lista que quieres: acción, fútbol, terror, campañas largas o multijugador local para jugar con tus patas. Cada consola sale con un catálogo pensado para ti, sin rellenos innecesarios. Mándame tu lista de favoritos al WhatsApp de Walfedw.",
            ["Elden Ring", "Persona 5", "Red Dead Redemption 2", "The Witcher 3"]),
        "dos_mandos": (
            "Multijugador local con consola flasheada",
            "Mito vs Realidad: jugar de a dos en casa",
            "¿Flasheada ya no puedes jugar con tu hermano?",
            "Falso. Todos los juegos con modo local siguen funcionando igual que siempre, con dos, tres o hasta cuatro mandos en la misma consola. Cuphead, Crash Team Racing, Rayman Legends y Mortal Kombat están listos para armar la reta en casa. Mándale este video y consulta al WhatsApp de Walfedw.",
            ["Cuphead", "Crash Team Racing Nitro-Fueled", "Rayman Legends", "Castle Crashers"]),
        "ps3_vieja": (
            "Si vale la pena flashear una PS3",
            "Mito vs Realidad: la PS3 sigue viva",
            "Dicen que la PS3 ya fue. Yo no estaría tan seguro.",
            "Tiene sus años, sí, pero su catálogo sigue siendo gigante. Demon's Souls, Metal Gear Solid 4, God of War III y Red Dead Redemption siguen dando horas de diversión. Con HEN instalado tienes todo a la mano sin depender de discos viejos. Si la tienes guardada, mándame una foto del modelo al WhatsApp de Walfedw.",
            ["Demon's Souls", "Red Dead Redemption", "Metal Gear Solid 4", "God of War III"]),
        "espacio_disco": (
            "Espacio de disco e instalación de juegos",
            "Mito vs Realidad: renueva tus juegos cuando quieras",
            "¿Te quedaste sin espacio en tu PS4 flasheada?",
            "No pasa nada: puedes borrar los juegos que ya terminaste y cargar nuevos cuando quieras, sin perder tu sistema flasheado. Incluso puedes usar un disco externo para llevar un catálogo mucho más grande listo para jugar. Si quieres renovar tu lista de juegos, escríbeme al WhatsApp de Walfedw.",
            ["Red Dead Redemption 2", "God of War Ragnarok", "The Last of Us Part II", "Ghost of Tsushima"]),
    },
}
