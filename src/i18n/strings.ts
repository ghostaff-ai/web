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
  ctaSubject: 'Quiero automatizar mi empresa',
  hero: {
    title: 'Ponemos agentes de IA a trabajar en tu empresa.',
    line: 'Vemos cómo trabajáis y automatizamos las tareas que se repiten. Ganas tiempo, ahorras dinero y solo pagas cuando lo notas.',
    secondary: 'Ver cómo trabajamos',
  },
  // The story under the hero, played by the scroll: what arrives on a Monday,
  // the agents doing it, and the owner's phone. Same examples as `agents`.
  story: {
    label: 'Un lunes en una empresa con Ghostaff',
    example: 'Ejemplo',
    // [big line, small line], one per moment
    beats: [
      ['Así empieza el lunes.', 'Correos, facturas, citas y mensajes. Todo a la vez.'],
      ['Tus agentes se ponen con ello.', 'Cada uno en lo suyo, desde primera hora.'],
      ['Y tú lo ves todo en el móvil.', 'Lo hecho, lo pendiente y lo que necesita tu sí.'],
    ],
    // [where it comes from, what arrives, when it was done, what the agent did]
    notes: [
      ['Correo', 'Factura de la luz: 214,30 €', '08:03', 'Archivada y cuadrada con el banco'],
      ['Correo', '«¿Tenéis hueco esta semana?»', '09:40', 'Cita el jueves a las 10:00'],
      ['Banco', 'Tres cobros sin conciliar', '08:20', 'Cuadrados con sus facturas'],
      ['WhatsApp', 'Proveedor: albarán de diciembre', '08:45', 'Guardado en Proveedores'],
      ['Redes', 'Toca publicar la oferta', '10:05', 'Borrador listo: espera tu sí'],
    ],
    phone: {
      from: 'Dirección',
      time: '10:10',
      body: 'Buenos días. Esta mañana tus agentes llevan 23 tareas hechas. Una necesita tu sí: la publicación de la oferta.',
      done: 'Hecho esta mañana',
      look: 'Ver',
      yes: 'Sí, publicar',
    },
    film: 'Dos fantasmas de Ghostaff ordenan las facturas de una mesa de oficina.',
  },
  steps: {
    title: 'Cómo trabajamos',
    body: 'Cuatro pasos. Tú no configuras nada.',
    items: [
      ['Nos cuentas tu empresa', 'Una conversación para entender cómo trabajáis, qué herramientas usáis y en qué se os va el tiempo.'],
      ['Te decimos qué automatizar', 'Un plan claro: qué tareas pueden hacer los agentes y cuánto te ahorras con cada una.'],
      ['Lo ponemos en marcha', 'Montamos tus agentes sobre lo que ya usas: correo, documentos, banco y redes.'],
      ['Pagas cuando notas el ahorro', 'Cuando los procesos ya funcionan y ves el ahorro, en dinero o en tiempo. Antes, no.'],
    ],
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
  footer: {
    rights: 'Ghostaff',
    ai: 'Escenas hechas con IA.',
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
  ctaSubject: 'I would like to automate my company',
  hero: {
    title: 'We put AI agents to work in your company.',
    line: 'We look at how you work and automate the tasks that repeat. You gain time, save money, and only pay once you notice it.',
    secondary: 'See how we work',
  },
  story: {
    label: 'A Monday in a company with Ghostaff',
    example: 'Example',
    beats: [
      ['This is how Monday starts.', 'Emails, invoices, bookings and messages. All at once.'],
      ['Your agents get on with it.', 'Each one on its own job, from first thing.'],
      ['And you see it all on your phone.', 'What’s done, what’s pending and what needs your yes.'],
    ],
    notes: [
      ['Email', 'Electricity bill: €214.30', '08:03', 'Filed and matched with the bank'],
      ['Email', '“Any time free this week?”', '09:40', 'Booked for Thursday at 10:00'],
      ['Bank', 'Three payments not reconciled', '08:20', 'Matched with their invoices'],
      ['WhatsApp', 'Supplier: December delivery note', '08:45', 'Saved under Suppliers'],
      ['Social', 'Time to post the offer', '10:05', 'Draft ready: waiting for your yes'],
    ],
    phone: {
      from: 'Management',
      time: '10:10',
      body: 'Good morning. Your agents have done 23 tasks this morning. One needs your yes: posting the offer.',
      done: 'Done this morning',
      look: 'View',
      yes: 'Yes, post it',
    },
    film: 'Two Ghostaff ghosts sort the invoices on an office desk.',
  },
  steps: {
    title: 'How we work',
    body: 'Four steps. You set up nothing.',
    items: [
      ['You tell us about your company', 'One conversation to understand how you work, which tools you use and where your time goes.'],
      ['We tell you what to automate', 'A clear plan: which tasks the agents can do and how much each one saves you.'],
      ['We set it up', 'We build your agents on what you already use: mail, documents, bank and social media.'],
      ['You pay once you notice the saving', 'Once the processes run and you see the saving, in money or in time. Not before.'],
    ],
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
  footer: {
    rights: 'Ghostaff',
    ai: 'Scenes made with AI.',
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

/** The address «Cuéntanos tu empresa» and the footer write to. */
export const CONTACT = 'hola@ghostaff.ai';
