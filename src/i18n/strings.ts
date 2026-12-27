// Every word a visitor reads, in both languages. Add a key to both or neither.
// The legal pages' body text is the one exception: it lives in src/legal/<lang>/*.md.
const es = {
  title: 'Ghostaff — automatizamos tu empresa con agentes de IA',
  description:
    'Automatización para pymes: vemos cómo trabajáis, ponemos agentes de IA a hacer las tareas que se repiten y solo pagas cuando notas el ahorro.',
  otherLang: 'English',
  skip: 'Saltar al contenido',
  nav: { label: 'Principal', how: 'Cómo trabajamos', agents: 'Agentes', gains: 'Ahorro', founders: 'Quiénes somos' },
  cta: 'Cuéntanos tu empresa',
  signIn: 'Entrar',
  hero: {
    title: 'Agentes de IA para pymes.',
    line: 'Vemos cómo trabajáis, automatizamos lo que se repite y solo pagas cuando notas el ahorro, en tiempo y en dinero.',
    secondary: 'Ver cómo trabajamos',
  },
  // The story under the hero, played by the scroll down a small company's building rendered in
  // Blender (docs/story.md): a Monday evening, after closing, one agent per room, each with its screen.
  story: {
    label: 'Un lunes en una tienda con Ghostaff',
    hint: 'Baja: un lunes con Ghostaff.',
    picture:
      'Un edificio de tres plantas en una esquina de barrio al anochecer: abajo una tienda y su almacén, arriba dos plantas de oficina. En cada sitio un fantasma de Ghostaff trabaja: cuadra las cuentas del mes, ordena el correo, prepara una oferta y cuenta el stock.',
    working: 'Trabajando',
    // One per floor, top to bottom. title: the line beside the screen; did: what the phone lists.
    // What each screen shows (Álvaro, 2026-12-27): the month in numbers, the inbox sorted, the offer, the stock.
    books: {
      name: 'Contabilidad', time: '19:05', state: 'Hecho', title: 'El mes, al día.',
      did: 'Cuentas del mes al día y banco cuadrado',
      // [label, figure, note]: the note only on the wide one
      figs: [['Ingresos', '18.420 €', ''], ['Gastos', '11.035 €', ''], ['Por cobrar', '2.180 €', '3 facturas · recordatorio enviado']],
      bank: 'Banco cuadrado hasta hoy', vat: 'IVA del trimestre: 1.312 € (estimado)',
    },
    desk: {
      name: 'Administración', time: '19:40', state: 'Hecho', title: 'Correo ordenado.',
      did: '28 correos leídos: 3 esperan tu sí', count: '28', counted: 'correos hoy',
      // [label, how many, share of the day's mail, needs the owner]
      bars: [['Archivados', '20', 71, false], ['Respondidos', '5', 18, false], ['Necesitan tu sí', '3', 11, true]],
    },
    social: {
      name: 'Marketing', time: '20:15', state: 'Espera tu sí', title: 'Oferta lista.',
      did: 'Oferta de enero lista: espera tu sí', caption: '−20 % en conservas esta semana.', ask: '¿Publicamos?', yes: 'Sí',
      photo: 'Latas de conserva sobre una mesa de la tienda, con un fantasma de Ghostaff detrás.',
    },
    stock: {
      name: 'Compras', time: '20:50', state: 'Hecho', title: 'Stock al día.',
      did: 'Stock contado: pedidas 20 cajas de tomate',
      // [product, what is left, share of a full shelf, running short]
      bars: [['Tomate triturado', '4 · pedido', 10, true], ['Atún en aceite', '26', 65, false], ['Aceite de oliva', '14', 35, false], ['Garbanzos', '31', 78, false]],
      order: 'Pedido: 20 cajas de tomate', when: 'Llega el miércoles',
    },
    end: 'Y tú lo ves todo en el móvil.',
    phone: {
      label: 'Resumen de Dirección en el móvil',
      from: 'Dirección',
      time: '21:00',
      body: 'Buenas noches. Desde que cerraste, tus agentes llevan 23 tareas hechas. Cuatro esperan tu sí: la oferta de enero y tres correos.',
      look: 'Ver',
      yes: 'Sí, publicar',
    },
  },

  // The four steps, as cards that land one by one (src/components/Steps.astro). Each card has a
  // small screen; the department names come from `story`.
  steps: {
    title: 'De contarnos tu empresa a notar el ahorro.',
    body: 'Cuatro pasos. Tú no configuras nada.',
    items: [
      ['Nos cuentas tu empresa', 'Una conversación para ver cómo trabajáis y en qué se os va el tiempo.'],
      ['Te decimos qué automatizar', 'Un plan claro: qué hace cada agente y cuánto tiempo te devuelve.'],
      ['Lo ponemos en marcha', 'Sobre lo que ya usas: correo, WhatsApp, banco y redes. Sin cambiar de programas.'],
      ['Pagas cuando notas el ahorro', 'Cuando ya funciona y lo ves, en tiempo o en dinero. Antes, no.'],
    ],
    // [who writes, text]: the owner (in) or us (us)
    chat: [
      ['in', 'Somos cuatro: tienda, almacén y reparto.'],
      ['in', 'Las facturas las apunto yo por la noche.'],
      ['us', 'Apuntado. Te preparamos un plan.'],
    ],
    week: 'Cada semana',
    setting: 'Preparando',
    running: 'En marcha',
    month: 'El primer mes',
    hours: 'de rutina hecha por tus agentes',
    money: 'en horas de oficina',
    pay: 'Ahora empiezas a pagar',
  },

  agents: {
    title: 'Así trabajan tus agentes.',
    body: 'Un agente por departamento, con las herramientas que ya usáis. Hacen el trabajo de rutina y te preguntan solo lo que te toca decidir.',
    tabs: 'Elige un departamento',
    example: 'Ejemplo',
    // Each department's agent and one piece of its work, step by step:
    // [time, what kind of step, what happened]. The last step is the result.
    items: [
      {
        ghost: 'secretaria', name: 'Atención', job: 'Correo, llamadas y citas.',
        flow: 'Un cliente pide cita por correo',
        steps: [
          ['09:12', 'Correo', '«¿Tenéis hueco esta semana?», de Marta López'],
          ['09:12', 'Agenda', 'Busca hueco: jueves a las 10:00'],
          ['09:13', 'Respuesta', '«Te reservo el jueves a las 10:00. ¿Te va bien?»'],
          ['09:40', 'Cita', 'Marta confirma y la cita queda en tu calendario'],
        ],
      },
      {
        ghost: 'finanzas', name: 'Contabilidad', job: 'Facturas, gastos y bancos.',
        flow: 'Llega una factura',
        steps: [
          ['08:02', 'Correo', 'Factura de la luz de octubre: 214,30 €'],
          ['08:02', 'Revisión', 'Coincide con el contrato y con el consumo'],
          ['08:03', 'Archivo', 'Guardada en Drive, en Facturas › 2026 › Octubre'],
          ['08:03', 'Libro', 'Apuntada y cuadrada con el cargo del banco'],
        ],
      },
      {
        ghost: 'redes', name: 'Marketing', job: 'Redes sociales y contenido.',
        flow: 'La publicación de la semana',
        steps: [
          ['Lun 10:00', 'Ideas', 'Tres propuestas, según lo que mejor funcionó el mes pasado'],
          ['Lun 10:05', 'Borrador', 'Texto e imagen de la que elegiste'],
          ['Lun 12:30', 'Tu sí', 'Nada se publica hasta que lo apruebas'],
          ['Mar 19:00', 'Publicado', 'En Instagram y LinkedIn, a la hora con más alcance'],
        ],
      },
      {
        ghost: 'base', name: 'Dirección', job: 'Lo que importa, cada día.',
        flow: 'Tu resumen de la mañana',
        steps: [
          ['08:25', 'Repaso', 'Lee lo que han hecho los demás agentes desde ayer'],
          ['08:28', 'Prioridades', 'Separa lo que necesita tu decisión de lo que ya está hecho'],
          ['08:30', 'Resumen', 'Tres líneas en el móvil: lo hecho, lo pendiente y lo urgente'],
          ['08:31', 'Decisiones', 'Las que son tuyas, cada una con un sí o un no'],
        ],
      },
    ],
  },
  gains: {
    title: 'Ganas tiempo. Ahorras dinero.',
    items: [
      ['Tiempo', 'Las horas que cada semana se van en facturas, correos, citas y redes vuelven a ti y a tu equipo, para lo que de verdad necesita a una persona.'],
      ['Dinero', 'El trabajo de rutina cuesta menos y no se para. Y no pagas hasta que los procesos funcionan y notas el ahorro.'],
    ],
    // [figure, what it means]
    facts: [
      ['24/7', 'Trabajan también de noche y en fin de semana.'],
      ['0', 'Correos, pagos o publicaciones que salgan sin tu sí.'],
      ['UE', 'Tus datos, en Europa y en un espacio solo de tu empresa.'],
    ],
  },
  faq: {
    title: 'Preguntas',
    items: [
      ['¿Actúan sin mi permiso?', 'No. Proponen y tú decides. Solo cuando un tipo de decisión ha salido bien muchas veces seguidas puedes dejar que la tomen solos, y puedes quitárselo cuando quieras.'],
      ['¿Dónde están mis datos?', 'En la Unión Europea, en un espacio solo de tu empresa. Los accesos a tus cuentas van cifrados y guardados aparte.'],
      ['¿Cuánto cuesta?', 'Depende de lo que automaticemos. Te lo decimos en la primera conversación, y solo pagas cuando los procesos funcionan y notas el ahorro.'],
    ],
  },
  founders: {
    title: 'Quiénes somos',
    body: 'Somos Álvaro y Jaime. Llevamos nuestras propias empresas con estos agentes; ahora los ponemos a trabajar en la tuya.',
    // [name, role, one line (empty until they send it), their ghost]
    people: [
      ['Álvaro Francisco Gil', 'Cofundador', '', 'secretaria'],
      ['Jaime Rubio', 'Cofundador', '', 'finanzas'],
    ],
  },
  final: {
    title: '¿Cuánto tiempo y dinero podrías ahorrar?',
    body: 'Cuéntanos tu empresa en 15 minutos y te decimos qué podemos automatizar. Sin compromiso.',
  },
  // «Cuéntanos tu empresa»: the form at /empieza (src/components/StartForm.astro), one question
  // at a time, asked by the Incorporación ghost. Answers go to the founders' space in the app.
  start: {
    title: 'Cuéntanos tu empresa',
    intro: 'Cuatro preguntas rápidas. Con esto vemos qué podemos automatizar y te escribimos.',
    step: 'Paso {n} de {total}',
    back: 'Atrás',
    next: 'Siguiente',
    send: 'Enviar',
    sending: 'Enviando…',
    sector: {
      q: '¿A qué se dedica tu empresa?',
      options: ['Ferretería', 'Clínica', 'Distribución', 'Gestoría', 'Comercio', 'Taller', 'Hostelería', 'Otra'],
      other: '¿Cuál?',
    },
    size: { q: '¿Cuántos sois?', options: ['Solo yo', '2 a 5', '6 a 20', '21 a 50', 'Más de 50'] },
    pains: {
      q: '¿Qué os quita más tiempo?',
      hint: 'Marca todas las que quieras.',
      options: ['Facturas y contabilidad', 'Atender a clientes', 'Pedidos y albaranes', 'Redes sociales', 'Agenda y citas', 'Presupuestos'],
      more: 'Cuéntanoslo con tus palabras (si quieres)',
      morePlaceholder: 'Por ejemplo: cada lunes pasamos los pedidos del correo a una hoja a mano.',
    },
    contact: {
      q: '¿Cómo te escribimos?',
      name: 'Tu nombre',
      company: 'Empresa',
      optional: 'opcional',
      email: 'Email',
      phone: 'Teléfono',
      prefer: '¿Por dónde prefieres?',
      channels: ['Email', 'Llamada', 'WhatsApp'],
      privacy: 'Usamos estos datos solo para contestarte. Si quieres que los borremos, escríbenos a {email}.',
    },
    need: {
      sector: 'Elige a qué se dedica tu empresa.',
      size: 'Elige cuántos sois.',
      pains: 'Marca al menos una, o cuéntanoslo con tus palabras.',
      name: 'Escribe tu nombre.',
      contact: 'Déjanos un email o un teléfono.',
      email: 'Ese email no parece completo.',
    },
    failed: 'No se ha podido enviar. Vuelve a probar en un momento o escríbenos a {email}.',
    done: {
      title: 'Recibido.',
      body: 'Ya lo tenemos. Lo leemos y te escribimos nosotros para ver tu empresa con calma.',
      back: 'Volver al inicio',
    },
  },
  footer: {
    rights: 'Ghostaff',
    contact: 'Contacto',
    privacy: 'Privacidad',
    terms: 'Términos',
  },
  notFound: { title: 'Aquí no hay nadie', body: 'Ni siquiera un fantasma. Esta página no existe.', back: 'Volver al inicio' },
  legal: {
    draft: 'Borrador sin publicar: solo se ve en local hasta que esté completo y revisado.',
    updated: 'Última actualización',
  },
};

type Strings = typeof es;

const en: Strings = {
  title: 'Ghostaff — we automate your company with AI agents',
  description:
    'Automation for small companies: we look at how you work, put AI agents on the tasks that repeat, and you pay once you notice the saving.',
  otherLang: 'Español',
  skip: 'Skip to content',
  nav: { label: 'Main', how: 'How we work', agents: 'Agents', gains: 'Savings', founders: 'About us' },
  cta: 'Tell us about your company',
  signIn: 'Sign in',
  hero: {
    title: 'AI agents for small companies.',
    line: 'We look at how you work, automate what repeats, and you only pay once you notice the saving, in time and in money.',
    secondary: 'See how we work',
  },
  story: {
    label: 'A Monday in a shop with Ghostaff',
    hint: 'Scroll down: a Monday with Ghostaff.',
    picture:
      'A three-storey building on a neighbourhood corner at dusk: a shop and its warehouse downstairs, two office floors above. In each one a Ghostaff ghost is at work: balancing the month’s accounts, sorting the mail, preparing an offer and counting the stock.',
    working: 'Working',
    books: {
      name: 'Accounts', time: '19:05', state: 'Done', title: 'The month, up to date.',
      did: 'Month’s accounts up to date, bank matched',
      figs: [['Income', '€18,420', ''], ['Costs', '€11,035', ''], ['To collect', '€2,180', '3 invoices · reminder sent']],
      bank: 'Bank matched up to today', vat: 'Quarter’s VAT: €1,312 (estimated)',
    },
    desk: {
      name: 'Admin', time: '19:40', state: 'Done', title: 'Inbox sorted.',
      did: '28 emails read: 3 wait for your yes', count: '28', counted: 'emails today',
      bars: [['Filed', '20', 71, false], ['Answered', '5', 18, false], ['Need your yes', '3', 11, true]],
    },
    social: {
      name: 'Marketing', time: '20:15', state: 'Waiting for your yes', title: 'Offer ready.',
      did: 'January offer ready: waiting for your yes', caption: '20% off tinned food this week.', ask: 'Shall we post it?', yes: 'Yes',
      photo: 'Tins of food on a table in the shop, with a Ghostaff ghost behind them.',
    },
    stock: {
      name: 'Purchasing', time: '20:50', state: 'Done', title: 'Stock up to date.',
      did: 'Stock counted: 20 boxes of tomatoes ordered',
      bars: [['Crushed tomatoes', '4 · ordered', 10, true], ['Tuna in oil', '26', 65, false], ['Olive oil', '14', 35, false], ['Chickpeas', '31', 78, false]],
      order: 'Order: 20 boxes of tomatoes', when: 'Arrives on Wednesday',
    },
    end: 'And you see it all on your phone.',
    phone: {
      label: 'Management’s summary on the phone',
      from: 'Management',
      time: '21:00',
      body: 'Good evening. Since you closed, your agents have done 23 tasks. Four wait for your yes: the January offer and three emails.',
      look: 'View',
      yes: 'Yes, post it',
    },
  },

  steps: {
    title: 'From telling us about your company to noticing the saving.',
    body: 'Four steps. You set up nothing.',
    items: [
      ['You tell us about your company', 'A conversation to see how you work and where your time goes.'],
      ['We tell you what to automate', 'A clear plan: what each agent does and how much time it gives you back.'],
      ['We set it up', 'On what you already use: email, WhatsApp, bank and social media. No new software.'],
      ['You pay once you notice the saving', 'Once it works and you see it, in time or in money. Not before.'],
    ],
    chat: [
      ['in', 'There are four of us: shop, warehouse and delivery.'],
      ['in', 'I enter the invoices myself at night.'],
      ['us', 'Noted. We will prepare a plan for you.'],
    ],
    week: 'Every week',
    setting: 'Setting up',
    running: 'Running',
    month: 'The first month',
    hours: 'of routine done by your agents',
    money: 'in office hours',
    pay: 'Now you start paying',
  },

  agents: {
    title: 'How your agents work.',
    body: 'One agent per department, on the tools you already use. They do the routine work and only ask you what is yours to decide.',
    tabs: 'Pick a department',
    example: 'Example',
    items: [
      {
        ghost: 'secretaria', name: 'Front desk', job: 'Mail, calls and appointments.',
        flow: 'A customer asks for an appointment by email',
        steps: [
          ['09:12', 'Email', '“Do you have a slot this week?”, from Marta López'],
          ['09:12', 'Calendar', 'Finds a slot: Thursday at 10:00'],
          ['09:13', 'Reply', '“I can book you on Thursday at 10:00. Does that work?”'],
          ['09:40', 'Booked', 'Marta confirms and the appointment is in your calendar'],
        ],
      },
      {
        ghost: 'finanzas', name: 'Accounting', job: 'Invoices, expenses and banks.',
        flow: 'An invoice arrives',
        steps: [
          ['08:02', 'Email', 'October’s electricity bill: €214.30'],
          ['08:02', 'Check', 'It matches the contract and the usage'],
          ['08:03', 'Filed', 'Saved in Drive, under Invoices › 2026 › October'],
          ['08:03', 'Books', 'Entered and matched with the bank charge'],
        ],
      },
      {
        ghost: 'redes', name: 'Marketing', job: 'Social media and content.',
        flow: 'This week’s post',
        steps: [
          ['Mon 10:00', 'Ideas', 'Three proposals, based on what worked best last month'],
          ['Mon 10:05', 'Draft', 'Text and image for the one you picked'],
          ['Mon 12:30', 'Your yes', 'Nothing is published until you approve it'],
          ['Tue 19:00', 'Published', 'On Instagram and LinkedIn, at the time with most reach'],
        ],
      },
      {
        ghost: 'base', name: 'Management', job: 'What matters, every day.',
        flow: 'Your morning summary',
        steps: [
          ['08:25', 'Review', 'Reads what the other agents have done since yesterday'],
          ['08:28', 'Priorities', 'Separates what needs your decision from what is done'],
          ['08:30', 'Summary', 'Three lines on your phone: done, pending and urgent'],
          ['08:31', 'Decisions', 'The ones that are yours, each with a yes or a no'],
        ],
      },
    ],
  },
  gains: {
    title: 'You gain time. You save money.',
    items: [
      ['Time', 'The hours that go every week on invoices, emails, appointments and social media come back to you and your team, for what really needs a person.'],
      ['Money', 'Routine work costs less and never stops. And you pay nothing until the processes run and you notice the saving.'],
    ],
    facts: [
      ['24/7', 'They work at night and at weekends too.'],
      ['0', 'Emails, payments or posts that go out without your yes.'],
      ['EU', 'Your data, in Europe, in a space that is only your company’s.'],
    ],
  },
  faq: {
    title: 'Questions',
    items: [
      ['Do they act without my permission?', 'No. They propose; you decide. Only once a kind of decision has gone right many times in a row can you let them take it alone, and you can take that back at any time.'],
      ['Where is my data?', 'In the European Union, in a space that is only your company’s. Access to your accounts is encrypted and kept apart.'],
      ['How much does it cost?', 'It depends on what we automate. We tell you in the first conversation, and you only pay once the processes run and you notice the saving.'],
    ],
  },
  founders: {
    title: 'About us',
    body: 'We are Álvaro and Jaime. We run our own companies with these agents; now we put them to work in yours.',
    people: [
      ['Álvaro Francisco Gil', 'Co-founder', '', 'secretaria'],
      ['Jaime Rubio', 'Co-founder', '', 'finanzas'],
    ],
  },
  final: {
    title: 'How much time and money could you save?',
    body: 'Tell us about your company in 15 minutes and we will tell you what we can automate. No commitment.',
  },
  start: {
    title: 'Tell us about your company',
    intro: 'Four quick questions. With them we can see what we could automate, and we get back to you.',
    step: 'Step {n} of {total}',
    back: 'Back',
    next: 'Next',
    send: 'Send',
    sending: 'Sending…',
    sector: {
      q: 'What does your company do?',
      options: ['Hardware shop', 'Clinic', 'Distribution', 'Accounting firm', 'Retail', 'Workshop', 'Hospitality', 'Something else'],
      other: 'What is it?',
    },
    size: { q: 'How many of you are there?', options: ['Just me', '2 to 5', '6 to 20', '21 to 50', 'More than 50'] },
    pains: {
      q: 'What takes up most of your time?',
      hint: 'Pick as many as you like.',
      options: ['Invoices and bookkeeping', 'Answering customers', 'Orders and delivery notes', 'Social media', 'Bookings and calendar', 'Quotes'],
      more: 'Tell us in your own words (optional)',
      morePlaceholder: 'For example: every Monday we copy the orders from email into a spreadsheet by hand.',
    },
    contact: {
      q: 'How should we get in touch?',
      name: 'Your name',
      company: 'Company',
      optional: 'optional',
      email: 'Email',
      phone: 'Phone',
      prefer: 'What do you prefer?',
      channels: ['Email', 'Call', 'WhatsApp'],
      privacy: 'We use these details only to reply to you. To have them deleted, write to {email}.',
    },
    need: {
      sector: 'Pick what your company does.',
      size: 'Pick how many of you there are.',
      pains: 'Pick at least one, or tell us in your own words.',
      name: 'Write your name.',
      contact: 'Leave us an email or a phone number.',
      email: 'That email does not look complete.',
    },
    failed: 'It could not be sent. Try again in a moment, or write to us at {email}.',
    done: {
      title: 'Got it.',
      body: 'We have it. We will read it and get in touch to look at your company properly.',
      back: 'Back to the home page',
    },
  },
  footer: {
    rights: 'Ghostaff',
    contact: 'Contact',
    privacy: 'Privacy',
    terms: 'Terms',
  },
  notFound: { title: 'Nobody here', body: 'Not even a ghost. This page does not exist.', back: 'Back to the home page' },
  legal: {
    draft: 'Unpublished draft: only visible locally until it is complete and reviewed.',
    updated: 'Last updated',
  },
};

export const strings = { es, en };
export type Lang = keyof typeof strings;
export const t = (lang: Lang) => strings[lang];

/** Where «Entrar» goes: the app's sign-in, served at /app beside this site (app repo, desktop-web.md). */
export const APP_SIGN_IN = '/app/entrar';

/** The address the footer writes to, and the one the form offers when it cannot send. */
export const CONTACT = 'hola@ghostaff.ai';

/** Where «Cuéntanos tu empresa» goes: the form, in each language. */
export const START = { es: '/empieza', en: '/en/start' } as const;

/** Where the form posts: the engine's /leads on beta, where the founders' space lives (app repo,
 *  apps/engine/src/leads.ts). PUBLIC_LEADS_URL points it at a local engine while developing. */
export const LEADS_URL: string = import.meta.env.PUBLIC_LEADS_URL ?? 'https://engine-1002624835789.europe-west1.run.app/leads';
