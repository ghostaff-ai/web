// Every word a visitor reads, in both languages. Add a key to both or neither.
// The legal pages' body text is the one exception: it lives in src/legal/<lang>/*.md.
const es = {
  title: 'Ghostaff — automatizamos tu empresa con agentes de IA',
  description:
    'Automatización para pymes: vemos cómo trabajáis, ponemos agentes de IA a hacer las tareas que se repiten y solo pagas cuando notas el ahorro.',
  otherLang: 'English',
  skip: 'Saltar al contenido',
  nav: { label: 'Principal', how: 'Cómo trabajamos', agents: 'Agentes', savings: 'Ahorro', founders: 'Quiénes somos' },
  cta: 'Cuéntanos tu empresa',
  signIn: 'Entrar',
  ctaSubject: 'Quiero automatizar mi empresa',
  hero: {
    title: 'Tu empresa, automatizada. Sin contratar a nadie.',
    line: 'Vemos cómo trabajáis, ponemos agentes de IA a hacer las tareas que se repiten y solo pagas cuando notas el ahorro.',
    secondary: 'Ver cómo trabajamos',
    canvas: 'Los fantasmas de Ghostaff, uno por departamento.',
    pause: 'Parar la animación',
    play: 'Reanudar la animación',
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
    title: 'Qué hacen tus agentes',
    body: 'Un agente por departamento. Hacen el trabajo de rutina y solo te preguntan lo que te toca decidir.',
    // [ghost, department, what it does]
    items: [
      ['finanzas', 'Contabilidad', 'Ordena facturas, gastos y movimientos del banco.'],
      ['secretaria', 'Atención', 'Lee el correo, contesta y gestiona las citas.'],
      ['redes', 'Marketing', 'Prepara y publica en tus redes.'],
      ['base', 'Dirección', 'Te cuenta cada día lo que importa.'],
    ],
    card: {
      label: 'Una decisión de Contabilidad, tal como te llega',
      agent: 'Contabilidad',
      question: '¿Pago la factura de luz de octubre?',
      amount: '214,30 €',
      reason: 'Coincide con el contrato y con el consumo de septiembre. Vence el viernes.',
      yes: 'Pagar',
      no: 'No',
      ask: 'Preguntar',
    },
    nothingWithoutYou: 'Nada sale sin ti: un correo, un pago o una publicación esperan a que digas que sí.',
  },
  savings: {
    title: 'Lo que te ahorras',
    body: 'Tu equipo deja el papeleo y se dedica a lo que de verdad necesita a una persona.',
    label: 'Coste al mes del trabajo de administración de una pyme, en un ejemplo',
    rows: [
      { name: 'Un puesto de administración', amount: '3.000 €', value: 3000 },
      { name: 'Un equipo de agentes', amount: '1.000 €', value: 1000 },
    ],
    perMonth: 'al mes',
    note: 'Es un ejemplo, no una promesa: cada empresa es distinta. En la primera conversación te damos tu cifra.',
  },
  trust: {
    title: 'Tus datos, tuyos',
    points: [
      ['En Europa', 'Todo se guarda en servidores de la Unión Europea, en un espacio solo de tu empresa.'],
      ['Nada sale sin ti', 'Ningún correo, pago o publicación sale sin que alguien de tu equipo lo apruebe.'],
      ['Te lo llevas todo', 'Lo exportas cuando quieras. Si te vas, te lo llevas.'],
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
    title: '¿Cuánto podrías ahorrar?',
    body: 'Cuéntanos tu empresa en 15 minutos y te decimos qué podemos automatizar. Sin compromiso.',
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
  nav: { label: 'Main', how: 'How we work', agents: 'Agents', savings: 'Savings', founders: 'About us' },
  cta: 'Tell us about your company',
  signIn: 'Sign in',
  ctaSubject: 'I would like to automate my company',
  hero: {
    title: 'Your company, automated. Without hiring anyone.',
    line: 'We look at how you work, put AI agents on the tasks that repeat, and you pay once you notice the saving.',
    secondary: 'See how we work',
    canvas: 'Ghostaff’s ghosts, one for each department.',
    pause: 'Stop the animation',
    play: 'Resume the animation',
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
    title: 'What your agents do',
    body: 'One agent per department. They do the routine work and only ask you what is yours to decide.',
    items: [
      ['finanzas', 'Accounting', 'Sorts invoices, expenses and bank movements.'],
      ['secretaria', 'Front desk', 'Reads the mail, answers it and handles appointments.'],
      ['redes', 'Marketing', 'Prepares and publishes on your social media.'],
      ['base', 'Management', 'Tells you every day what matters.'],
    ],
    card: {
      label: 'A decision from Accounting, as it reaches you',
      agent: 'Accounting',
      question: 'Shall I pay October’s electricity bill?',
      amount: '€214.30',
      reason: 'It matches the contract and September’s usage. Due Friday.',
      yes: 'Pay',
      no: 'No',
      ask: 'Ask',
    },
    nothingWithoutYou: 'Nothing leaves without you: an email, a payment or a post waits for your yes.',
  },
  savings: {
    title: 'What you save',
    body: 'Your team leaves the paperwork behind and works on what really needs a person.',
    label: 'Monthly cost of a small company’s admin work, in one example',
    rows: [
      { name: 'An administrative post', amount: '€3,000', value: 3000 },
      { name: 'A team of agents', amount: '€1,000', value: 1000 },
    ],
    perMonth: 'a month',
    note: 'An example, not a promise: every company is different. In the first conversation we give you your figure.',
  },
  trust: {
    title: 'Your data, yours',
    points: [
      ['In Europe', 'Everything is stored on servers in the European Union, in a space that is only your company’s.'],
      ['Nothing leaves without you', 'No email, payment or post goes out until someone on your team approves it.'],
      ['You take it all', 'Export it whenever you want. If you leave, you take everything with you.'],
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
    title: 'How much could you save?',
    body: 'Tell us about your company in 15 minutes and we will tell you what we can automate. No commitment.',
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

/** The address «Cuéntanos tu empresa» and the footer write to. */
export const CONTACT = 'hola@ghostaff.ai';
