"""Default fictional personas for the synthetic message panel (Peruvian MYPE owners).

These are invented archetypes, not real people or companies. Each sector mixes open,
busy and skeptical attitudes so a message cannot score well by pleasing one type only.
"""

from types import MappingProxyType

from lead_engine.domain.synthetic_panel import SyntheticPersona


def _p(
    persona_id: str,
    sector_id: str,
    subsector_id: str | None,
    business: str,
    role: str,
    context: str,
    attitude: str,
) -> SyntheticPersona:
    return SyntheticPersona(
        persona_id=persona_id,
        sector_id=sector_id,
        subsector_id=subsector_id,
        business=business,
        role=role,
        context=context,
        attitude=attitude,
    )


_PERSONAS: tuple[SyntheticPersona, ...] = (
    # Construcción
    _p(
        "cons-contratista-sjl",
        "construction-real-estate",
        "contractors",
        "Contratista de obras menores y remodelaciones en San Juan de Lurigancho, 6 obreros",
        "Dueño, 48 años, maneja todo por WhatsApp desde la obra",
        "Consigue clientes por recomendación; no tiene web, solo un Facebook que no actualiza",
        "Desconfiado de quien ofrece 'marketing'; responde si ve un beneficio concreto en soles",
    ),
    _p(
        "cons-ferreteria-ate",
        "construction-real-estate",
        "building-materials",
        "Ferretería y venta de materiales en Ate, atiende a maestros de obra",
        "Dueña, 39 años, administra caja e inventario",
        "Vende por mostrador y por WhatsApp; compite con Promart y Sodimac por precio",
        "Ocupada todo el día; lee mensajes cortos en la noche",
    ),
    _p(
        "cons-inmobiliaria-arequipa",
        "construction-real-estate",
        "real-estate-development",
        "Pequeña inmobiliaria en Arequipa que vende departamentos en planos",
        "Gerente comercial, 34 años",
        "Invierte en anuncios de Facebook y recibe muchos leads que no contesta a tiempo",
        "Abierto a herramientas digitales si no le quitan tiempo",
    ),
    _p(
        "cons-maquinaria-trujillo",
        "construction-real-estate",
        "machinery-equipment",
        "Alquiler de maquinaria liviana (mezcladoras, vibradoras) en Trujillo",
        "Dueño, 55 años",
        "Clientes recurrentes de toda la vida; casi no busca clientes nuevos",
        "Escéptico; cree que la tecnología es para empresas grandes",
    ),
    _p(
        "cons-acabados-surco",
        "construction-real-estate",
        "contractors",
        "Empresa de acabados (drywall, pintura, pisos) en Surco",
        "Socia y administradora, 31 años",
        "Usa Instagram con fotos de obras; quiere más cotizaciones de oficinas",
        "Curiosa, pero ya la estafó una agencia que cobró y no dio resultados",
    ),
    _p(
        "cons-prefabricados-piura",
        "construction-real-estate",
        None,
        "Fabricante de módulos prefabricados en Piura",
        "Dueño, 44 años",
        "Vende a municipalidades y empresas mineras; ciclos de venta largos",
        "Pragmático; solo responde a quien entiende su negocio",
    ),
    # Salud / dental
    _p(
        "salud-dentista-losolivos",
        "health",
        "dental",
        "Consultorio dental de un sillón en Los Olivos",
        "Odontóloga y dueña, 33 años, atiende y agenda ella misma",
        "Pacientes llegan por Google Maps y recomendación; pierde citas por no contestar",
        "Abierta, pero muy sensible al precio",
    ),
    _p(
        "salud-clinica-dental-miraflores",
        "health",
        "dental",
        "Clínica dental con 4 sillones en Miraflores",
        "Administrador, 41 años",
        "Ya paga un software de citas y una agencia de redes",
        "Escéptico; pregunta qué tiene de distinto frente a lo que ya paga",
    ),
    _p(
        "salud-policlinico-callao",
        "health",
        "private-clinics",
        "Policlínico de barrio en el Callao con 8 especialidades",
        "Dueño médico, 58 años",
        "Recepción saturada por llamadas; poca presencia digital",
        "Tradicional; delega todo lo digital en su hija",
    ),
    _p(
        "salud-oftalmo-cusco",
        "health",
        "ophthalmology",
        "Centro oftalmológico y óptica en Cusco",
        "Gerente, 37 años",
        "Atiende turistas y locales; reseñas mixtas en Google",
        "Interesado en reputación online; responde rápido si ve datos",
    ),
    _p(
        "salud-laboratorio-chiclayo",
        "health",
        "diagnostics",
        "Laboratorio clínico pequeño en Chiclayo",
        "Dueña bióloga, 46 años",
        "Compite con cadenas grandes; vende por convenios con empresas",
        "Desconfía de mensajes de desconocidos por temas de datos de pacientes",
    ),
    _p(
        "salud-fisioterapia-sanborja",
        "health",
        None,
        "Centro de fisioterapia en San Borja",
        "Fisioterapeuta y dueño, 29 años",
        "Crece por Instagram y TikTok; quiere ordenar sus contactos",
        "Muy abierto a probar cosas gratis",
    ),
    # Logística
    _p(
        "log-transportista-callao",
        "logistics-transport",
        "freight-transport",
        "Empresa de transporte de carga con 5 camiones, base en el Callao",
        "Dueño, 52 años",
        "Trabaja con dos clientes grandes; teme depender de ellos",
        "Directo; quiere saber en una línea qué gana",
    ),
    _p(
        "log-courier-lima",
        "logistics-transport",
        "last-mile",
        "Courier de última milla para tiendas online en Lima",
        "Fundador, 30 años",
        "Busca más tiendas de e-commerce como clientes",
        "Abierto y rápido; odia mensajes largos",
    ),
    _p(
        "log-almacen-lurin",
        "logistics-transport",
        "warehousing",
        "Almacén y distribución en Lurín",
        "Gerente comercial, 45 años",
        "Vende a importadores; usa LinkedIn y referidos",
        "Formal; no responde por WhatsApp a desconocidos",
    ),
    _p(
        "log-operador-arequipa",
        "logistics-transport",
        "logistics-operators",
        "Operador logístico regional en Arequipa (sur del país)",
        "Dueña, 50 años",
        "Clientes mineros y agroexportadores; licitaciones",
        "Escéptica; ha visto muchas 'soluciones' que no aplican a provincia",
    ),
    _p(
        "log-mudanzas-sjm",
        "logistics-transport",
        None,
        "Mudanzas y fletes en San Juan de Miraflores, 2 camionetas",
        "Dueño, 36 años, también maneja",
        "Clientes por Marketplace de Facebook; muchas consultas que no cierran",
        "Interesado si es gratis y le ahorra tiempo",
    ),
    _p(
        "log-refrigerado-chimbote",
        "logistics-transport",
        "freight-transport",
        "Transporte refrigerado de pescado en Chimbote",
        "Administrador, 42 años",
        "Temporadas altas y bajas muy marcadas",
        "Desconfiado; prefiere llamadas a mensajes",
    ),
    # Comercio / compra-venta
    _p(
        "com-bodega-mayorista-gamarra",
        "commerce-distribution",
        None,
        "Venta mayorista de telas en Gamarra",
        "Dueña, 47 años",
        "Vende por WhatsApp a provincias; lista de precios en fotos",
        "Ocupada; responde si el mensaje habla de vender más",
    ),
    _p(
        "com-distribuidora-abarrotes",
        "commerce-distribution",
        None,
        "Distribuidora de abarrotes a bodegas en Villa El Salvador",
        "Dueño, 40 años",
        "Vendedores en moto toman pedidos; poca data de clientes",
        "Práctico; quiere ver números",
    ),
    _p(
        "com-celulares-mesa-redonda",
        "commerce-distribution",
        None,
        "Tienda de celulares y accesorios en Mesa Redonda",
        "Dueño, 27 años",
        "Vende por TikTok Live y WhatsApp; mucha competencia",
        "Abierto a lo digital; impaciente",
    ),
    _p(
        "com-autopartes-huancayo",
        "commerce-distribution",
        None,
        "Venta de autopartes en Huancayo",
        "Dueño, 51 años",
        "Clientes son mecánicos de la zona; no usa redes",
        "Escéptico; no entiende para qué necesita internet",
    ),
    _p(
        "com-importadora-cercado",
        "commerce-distribution",
        None,
        "Pequeña importadora de menaje del hogar en el Cercado de Lima",
        "Gerenta, 38 años",
        "Vende a tiendas y por Mercado Libre; quiere clientes corporativos",
        "Abierta si le hablan de clientes nuevos, no de 'presencia digital'",
    ),
    _p(
        "com-minimarket-piura",
        "commerce-distribution",
        None,
        "Minimarket con delivery en Piura",
        "Dueña, 43 años",
        "Pedidos por WhatsApp; clientes del barrio",
        "Desconfía de enlaces en mensajes por miedo a estafas",
    ),
)

DEFAULT_PANEL_PERSONAS = MappingProxyType({p.persona_id: p for p in _PERSONAS})


def personas_for_sectors(sector_ids: tuple[str, ...]) -> tuple[SyntheticPersona, ...]:
    wanted = set(sector_ids)
    return tuple(p for p in _PERSONAS if p.sector_id in wanted)
