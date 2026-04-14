from odoo import api, models, fields, _
from odoo.exceptions import UserError

class ResPartner(models.Model):
    _name = 'res.partner'
    _inherit = 'res.partner'

    # Empresa #
    ############################ Informacion General ########################
    talent_profile = fields.Boolean(string="Talento", default=False)
    company_profile = fields.Boolean(string="Empresa", default=False)
    comercial_name = fields.Char(string="Nombre Comercial", size=80)
    classified = fields.Selection([
        ('MI','Micro (hasta 10)'),
        ('PE','Pequeña (11 a 30)'),
        ('ME','Mediana (31 a 100)'),
        ('GR','Grande (más de 100)'),
        ('EM','Emprendedor'),
        ('IN','Incubadora'),
        ('ES','Empresa social')], string="Clasificación") 
    geo_impact = fields.Selection([
        ('VI','Venta por internet'),
        ('LO','Local'),
        ('ES','Estatal'),
        ('RE','Regional'),
        ('NA','Nacional'),
        ('IN','Internacional')], string='Impacto geográfico')
    operation_years = fields.Selection([
        ('0','Menos de 2'),
        ('1','De 3 a 10'),
        ('2','De 11 a 20'),
        ('3','Más de 20'),
        ('4','Por arrancar')], string='Años de operación')
    human_capital = fields.Selection([
        ('1','Menos de 10'),
        ('2','De 11 a 30'),
        ('3','De 31 a 100'),
        ('4','Más de 100')], string='Capital humano (#)')
    anual_income = fields.Selection([
        ('1','Menos de 4'),
        ('2','De 4 a 40'),
        ('3','De 41 a 100'),
        ('4','De 101 a 250'),
        ('5','Más de 250')], string='Ingreso anual (MXN millones)')
    sector_id = fields.Many2one('partner.sector', string='Sector')
    subsector_id = fields.Many2one('partner.subsector', string='Subsector')
    sector_activity_id = fields.Many2one('partner.activities', string='Actividad específica')
    activity_reference = fields.Char(related="sector_activity_id.name", string="Actividad")
    other_activity = fields.Char(string="Otro (Especificar)", size=80)

    ############################ Aportacion de valor al mercado ########################
    priority_segment = fields.Char(string="Segmento Prioritario", size=120)
    primary_segment = fields.Char(string="Segmento Primario", size=120)
    secondary_segment = fields.Char(string="Segmento Secundario", size=120)
    priority_factor = fields.Char(string="Factor Prioritario", size=120)
    primary_factor = fields.Char(string="Factor Primario", size=120)
    secondary_factor = fields.Char(string="Factor Secundario", size=120)
    priority_objective = fields.Char(string="Objetivo Prioritario", size=120)
    primary_objective = fields.Char(string="Objetivo Primario", size=120)
    secondary_objective = fields.Char(string="Objetivo Secundario", size=120)
    proposal_value = fields.Char(string="Propuesta de Valor", size=300)
    effectiveness_security = fields.Char(string="Seguridad de Efectividad", size=300)
   
    ############################ Fortalezas y requerimientos ########################
    # Visión Empresarial #
    vision_strength1_id = fields.Many2one('partner.vision', string="Fortaleza v1")
    vision_strength2_id = fields.Many2one('partner.vision', string="Fortaleza v2")
    vision_strength3_id = fields.Many2one('partner.vision', string="Fortaleza v3")
    vision_requirement1_id = fields.Many2one('partner.vision', string="Requerimiento v1")
    vision_requirement2_id = fields.Many2one('partner.vision', string="Requerimiento v2")
    vision_requirement3_id = fields.Many2one('partner.vision', string="Requerimiento v3")
    vision_reference = fields.Char(related="vision_requirement3_id.name", string="Vision")
    vision_other_requirement = fields.Char(string="Otro requerimiento(Vision)")
    # Cultura Corporativo #
    culture_strength1_id = fields.Many2one('partner.culture', string="Fortaleza C1")
    culture_strength2_id = fields.Many2one('partner.culture', string="Fortaleza C2")
    culture_strength3_id = fields.Many2one('partner.culture', string="Fortaleza c3")
    culture_requirement1_id = fields.Many2one('partner.culture', string="Requerimiento c1")
    culture_requirement2_id = fields.Many2one('partner.culture', string="Requerimiento c2")
    culture_requirement3_id = fields.Many2one('partner.culture', string="Requerimiento c3")
    culture_reference = fields.Char(related="culture_requirement3_id.name", string="Cultura")
    culture_other_requirement = fields.Char(string="Otro requerimiento(Cultura)")
    # Institucionalización #
    inst_strength1_id = fields.Many2one('partner.institutionalization', string="Fortaleza i1")
    inst_strength2_id = fields.Many2one('partner.institutionalization', string="Fortaleza i2")
    inst_strength3_id = fields.Many2one('partner.institutionalization', string="Fortaleza i3")
    inst_requirement1_id = fields.Many2one('partner.institutionalization', string="Requerimiento i1")
    inst_requirement2_id = fields.Many2one('partner.institutionalization', string="Requerimiento i2")
    inst_requirement3_id = fields.Many2one('partner.institutionalization', string="Requerimiento i3")
    inst_reference = fields.Char(related="inst_requirement3_id.name", string="Institucionalización")
    inst_other_requirement = fields.Char(string="Otro requerimiento(Institucionalización)")
    # Saber Hacer #
    know_strength1_id = fields.Many2one('partner.knowledge', string="Fortaleza sh1")
    know_strength2_id = fields.Many2one('partner.knowledge', string="Fortaleza sh2")
    know_strength3_id = fields.Many2one('partner.knowledge', string="Fortaleza sh3")
    know_requirement1_id = fields.Many2one('partner.knowledge', string="Requerimiento sh1")
    know_requirement2_id = fields.Many2one('partner.knowledge', string="Requerimiento sh2")
    know_requirement3_id = fields.Many2one('partner.knowledge', string="Requerimiento sh3")
    know_reference = fields.Char(related="know_requirement3_id.name", string="Saber")
    know_other_requirement = fields.Char(string="Otro requerimiento(Saber Hacer)")
    # Medición Desempeño #
    performance_strength1_id = fields.Many2one('partner.performance', string="Fortaleza md1")
    performance_strength2_id = fields.Many2one('partner.performance', string="Fortaleza md2")
    performance_strength3_id = fields.Many2one('partner.performance', string="Fortaleza md3")
    performance_requirement1_id = fields.Many2one('partner.performance', string="Requerimiento md1")
    performance_requirement2_id = fields.Many2one('partner.performance', string="Requerimiento md2")
    performance_requirement3_id = fields.Many2one('partner.performance', string="Requerimiento md3")
    performance_reference = fields.Char(related="performance_requirement3_id.name", string="Desempeño")
    performance_other_requirement = fields.Char(string="Otro requerimiento(Medición Desempeño)")
    # Gestión Capital Humano #
    hc_strength1_id = fields.Many2one('partner.hc', string="Fortaleza ch1")
    hc_strength2_id = fields.Many2one('partner.hc', string="Fortaleza ch2")
    hc_strength3_id = fields.Many2one('partner.hc', string="Fortaleza ch3")
    hc_requirement1_id = fields.Many2one('partner.hc', string="Requerimiento ch1")
    hc_requirement2_id = fields.Many2one('partner.hc', string="Requerimiento ch2")
    hc_requirement3_id = fields.Many2one('partner.hc', string="Requerimiento ch3")
    hc_reference = fields.Char(related="hc_requirement3_id.name", string="Gestion")
    hc_other_requirement = fields.Char(string="Otro requerimiento(Capital Humano)")
    # Requiere Talento #
    talent_required = fields.Selection([
        ('si','Si'),
        ('no','No')], string="¿Requiere talento?", default='no')
    talent_kind1 = fields.Many2one('partner.experience.area', string="Talento 1")
    talent_kind2 = fields.Many2one('partner.experience.area', string="Talento 2")
    talent_kind3 = fields.Many2one('partner.experience.area', string="Talento 3")
    talent_kind4 = fields.Many2one('partner.experience.area', string="Talento 4")
    kind_position1 = fields.Many2one('partner.area.position', string="Posicion 1")
    kind_position2 = fields.Many2one('partner.area.position', string="Posicion 2")
    kind_position3 = fields.Many2one('partner.area.position', string="Posicion 3")
    kind_position4 = fields.Many2one('partner.area.position', string="Posicion 4")
    positions_number1 = fields.Integer(string="# Posiciones 1")
    positions_number2 = fields.Integer(string="# Posiciones 2")
    positions_number3 = fields.Integer(string="# Posiciones 3")
    positions_number4 = fields.Integer(string="# Posiciones 4")
    contract_priority1 = fields.Selection([
        ('a','Alta'),
        ('m','Media'),
        ('b','Baja')],string="Prioridad 1")
    contract_priority2 = fields.Selection([
        ('a','Alta'),
        ('m','Media'),
        ('b','Baja')],string="Prioridad 2")
    contract_priority3 = fields.Selection([
        ('a','Alta'),
        ('m','Media'),
        ('b','Baja')],string="Prioridad 3")
    contract_priority4 = fields.Selection([
        ('a','Alta'),
        ('m','Media'),
        ('b','Baja')],string="Prioridad 4")
    # Procesos de Negocio #
    bp_strength1_id = fields.Many2one('partner.bp', string="Fortaleza bp1")
    bp_strength2_id = fields.Many2one('partner.bp', string="Fortaleza bp2")
    bp_strength3_id = fields.Many2one('partner.bp', string="Fortaleza bp3")
    bp_requirement1_id = fields.Many2one('partner.bp', string="Requerimiento bp1")
    bp_requirement2_id = fields.Many2one('partner.bp', string="Requerimiento bp2")
    bp_requirement3_id = fields.Many2one('partner.bp', string="Requerimiento bp3")
    bp_reference = fields.Char(related="bp_requirement3_id.name", string="Proceso")
    bp_other_requirement = fields.Char(string="Otro requerimiento(Capital Humano)")
    # Ingenieria de Negocio #
    be_strength1_id = fields.Many2one('partner.be', string="Fortaleza be1")
    be_strength2_id = fields.Many2one('partner.be', string="Fortaleza be2")
    be_strength3_id = fields.Many2one('partner.be', string="Fortaleza be3")
    be_requirement1_id = fields.Many2one('partner.be', string="Requerimiento be1")
    be_requirement2_id = fields.Many2one('partner.be', string="Requerimiento be2")
    be_requirement3_id = fields.Many2one('partner.be', string="Requerimiento be3")
    be_reference = fields.Char(related="be_requirement3_id.name", string="Ingenieria")
    be_other_requirement = fields.Char(string="Otro requerimiento(Capital Humano)")
    # Estructura de Soporte #
    ss_strength1_id = fields.Many2one('partner.ss', string="Fortaleza ss1")
    ss_strength2_id = fields.Many2one('partner.ss', string="Fortaleza ss2")
    ss_strength3_id = fields.Many2one('partner.ss', string="Fortaleza ss3")
    ss_requirement1_id = fields.Many2one('partner.ss', string="Requerimiento s1")
    ss_requirement2_id = fields.Many2one('partner.ss', string="Requerimiento ss2")
    ss_requirement3_id = fields.Many2one('partner.ss', string="Requerimiento ss3")
    ss_reference = fields.Char(related="ss_requirement3_id.name", string="Estructura")
    ss_other_requirement = fields.Char(string="Otro requerimiento(Capital Humano)")
    # Datos de Contacto #
    contact_name = fields.Char(string="Nombre y Apellido")
    linkedin = fields.Char(string="Linkedin")
    facebook = fields.Char(string="Facebook")
    youtube = fields.Char(string="Youtube")
    registry_status = fields.Selection([('v','Validado'),('c','Certificado')], string="Estado del Registro")

    # Talento #
    ############################ Informacion General ########################
    gender = fields.Selection([
        ('m','M'),
        ('h','H')], string="Genero")
    grade = fields.Selection([
        ('p','Preparatoria'),
        ('l','Licenciatura'),
        ('d','Diplomado'),
        ('m','Maestría'),
        ('doc','Doctorado'),
        ('ct','Carrera técnica'),
        ('o','Otro')], string="Grado Acádemico", default='p')
    grade_other = fields.Char(string="Especificar grado")
    years_of_experience = fields.Integer(string="Años de Experiencia")

    # Aportación de valor al mercado laboral #
    ideal_work = fields.Selection([
        ('e','Empleado'),
        ('i','Intrapreneur'),
        ('f','Freelance'),
        ('o','Otro')], string="¿Cuál es tu trabajo ideal?", default='e')
    ideal_other = fields.Char(string="Otro trabajo", size=120)
    modality_work = fields.Selection([
        ('of','Oficina'),
        ('fo','Fuera de Oficina'),
        ('o','Otro')], string="Modalidad de trabajo", default='of')
    modality_other = fields.Char(string="Otra modalidad", size=120)
    experience_area = fields.Many2one('partner.experience.area', string="¿En qué área tienes más experiencia?")
    experience_position = fields.Many2one('partner.area.position', string="Cuál es tu posición actual o reciente?")
    specific_activities = fields.Char(string="¿En que actividades específicas aportas más valor agregado?", size=300)
    residencial_change = fields.Selection([
        ('s','Si'),
        ('n','No')], string="¿Estás disponible para trabajar en otro estado de país o del extranjero?", default="n")
    place_of_change = fields.Selection([
        ('n','Nacional'),
        ('i','Internacional'),
        ('a','Ambas')], string="Lugar de cambio de trabajo")

    # Comparte tus competencias desarrolladas y por mejorar #
    # Actitud #
    ta_developed1 = fields.Many2one('partner.ta', string="Actitud Desarrollada 1")
    ta_developed2 = fields.Many2one('partner.ta', string="Actitud Desarrollada 2")
    ta_developed3 = fields.Many2one('partner.ta', string="Actitud Desarrollada 3")
    ta_to_improve1 = fields.Many2one('partner.ta', string="Actitud por mejorar 1")
    ta_to_improve2 = fields.Many2one('partner.ta', string="Actitud por mejorar 2")
    ta_to_improve3 = fields.Many2one('partner.ta', string="Actitud por mejorar 3")
    # Conocimiento #
    tk_developed1 = fields.Many2one('partner.tk', string="Conocomiento Desarrollado 1")
    tk_developed2 = fields.Many2one('partner.tk', string="Conocimiento Desarrollado 2")
    tk_developed3 = fields.Many2one('partner.tk', string="Conocimiento Desarrollado 3")
    tk_to_improve1 = fields.Many2one('partner.tk', string="Conocimiento por mejorar 1")
    tk_to_improve2 = fields.Many2one('partner.tk', string="Conocimiento por mejorar 2")
    tk_to_improve3 = fields.Many2one('partner.tk', string="Conocimiento por mejorar 3")
    # Comunicación Efectiva #
    tc_developed1 = fields.Many2one('partner.tc', string="Comunicación Desarrollada 1")
    tc_developed2 = fields.Many2one('partner.tc', string="Comunicación Desarrollada 2")
    tc_developed3 = fields.Many2one('partner.tc', string="Comunicación Desarrollada 3")
    tc_to_improve1 = fields.Many2one('partner.tc', string="Comunicación por mejorar 1")
    tc_to_improve2 = fields.Many2one('partner.tc', string="Comunicación por mejorar 2")
    tc_to_improve3 = fields.Many2one('partner.tc', string="Comunicación por mejorar 3")
    # Influencia y Persuación #
    ti_developed1 = fields.Many2one('partner.ti', string="Influencia Desarrollada 1")
    ti_developed2 = fields.Many2one('partner.ti', string="Influencia Desarrollada 2")
    ti_developed3 = fields.Many2one('partner.ti', string="Influencia Desarrollada 3")
    ti_to_improve1 = fields.Many2one('partner.ti', string="Influencia por mejorar 1")
    ti_to_improve2 = fields.Many2one('partner.ti', string="Influencia por mejorar 2")
    ti_to_improve3 = fields.Many2one('partner.ti', string="Influencia por mejorar 3")
    # Intrapersonal #
    intra_developed1 = fields.Many2one('partner.intra', string="Intrapersonal Desarrollada 1")
    intra_developed2 = fields.Many2one('partner.intra', string="Intrapersonal Desarrollada 2")
    intra_developed3 = fields.Many2one('partner.intra', string="Intrapersonal Desarrollada 3")
    intra_to_improve1 = fields.Many2one('partner.intra', string="Intrapersonal por mejorar 1")
    intra_to_improve2 = fields.Many2one('partner.intra', string="Intrapersonal por mejorar 2")
    intra_to_improve3 = fields.Many2one('partner.intra', string="Intrapersonal por mejorar 3")
    # Interpersonal #
    inter_developed1 = fields.Many2one('partner.inter', string="Interpersonal Desarrollada 1")
    inter_developed2 = fields.Many2one('partner.inter', string="Interpersonal Desarrollada 2")
    inter_developed3 = fields.Many2one('partner.inter', string="Interpersonal Desarrollada 3")
    inter_to_improve1 = fields.Many2one('partner.inter', string="Interpersonal por mejorar 1")
    inter_to_improve2 = fields.Many2one('partner.inter', string="Interpersonal por mejorar 2")
    inter_to_improve3 = fields.Many2one('partner.inter', string="Interpersonal por mejorar 3")
