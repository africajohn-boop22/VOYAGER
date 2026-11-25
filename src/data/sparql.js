/**
 * Live Wikidata SPARQL pools.
 *
 * Deliberately NO sitelink filters: filters silently rejected correct answers
 * (Wyoming, Dubnium, minor EU states, most Nobel laureates). Sitelinks are
 * fetched only so the app can rank the pool locally.
 */
export const SPARQL_TEMPLATES = [
  {
    id: 'wd-oscar-best-picture',
    localId: 'best-picture',
    genre: 'Pop Culture & Cinema',
    icon: '🏆',
    q: 'Name any film that won the Academy Award for Best Picture.',
    hint: 'Over 95 films have won since Wings (1927).',
    sparql: `SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE {
  ?item wdt:P31 wd:Q11424; wdt:P166 wd:Q102427; wikibase:sitelinks ?sitelinks.
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} ORDER BY DESC(?sitelinks) LIMIT 200`,
  },
  {
    id: 'wd-pixar-films',
    localId: 'pixar-films',
    genre: 'Pop Culture & Cinema',
    icon: '🎬',
    q: 'Name any feature film produced by Pixar Animation Studios.',
    hint: 'Think Toy Story, Finding Nemo, Coco, Ratatouille, Luca, or Turning Red.',
    sparql: `SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE {
  ?item wdt:P31 wd:Q11424; wdt:P272 wd:Q127552; wikibase:sitelinks ?sitelinks.
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} ORDER BY DESC(?sitelinks) LIMIT 120`,
  },
  {
    id: 'wd-ghibli-films',
    localId: 'ghibli-films',
    genre: 'Pop Culture & Cinema',
    icon: '🐉',
    q: 'Name any feature film produced by Studio Ghibli.',
    hint: 'Spirited Away, Ponyo, Princess Mononoke, Whisper of the Heart…',
    sparql: `SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE {
  ?item wdt:P31 wd:Q11424; wdt:P272 wd:Q182950; wikibase:sitelinks ?sitelinks.
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} ORDER BY DESC(?sitelinks) LIMIT 120`,
  },
  {
    id: 'wd-eu-members',
    localId: 'eu-members',
    genre: 'Geography',
    icon: '🇪🇺',
    q: 'Name any current member state of the European Union.',
    hint: '27 members — from France and Germany to Malta and Estonia.',
    sparql: `SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE {
  ?item wdt:P463 wd:Q458; wdt:P31 wd:Q3624078; wikibase:sitelinks ?sitelinks.
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} ORDER BY DESC(?sitelinks) LIMIT 80`,
  },
  {
    id: 'wd-us-states',
    localId: 'us-states',
    genre: 'Geography',
    icon: '🇺🇸',
    q: 'Name any US state.',
    hint: 'Every state from California and Texas to Delaware and Wyoming is indexed.',
    sparql: `SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE {
  ?item wdt:P31 wd:Q35657; wikibase:sitelinks ?sitelinks.
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} ORDER BY DESC(?sitelinks) LIMIT 120`,
  },
  {
    id: 'wd-sovereign-states',
    localId: 'countries',
    genre: 'Geography',
    icon: '🌍',
    q: 'Name any sovereign country in the world.',
    hint: 'Nearly 200 states qualify — microstates are the rarest answers.',
    sparql: `SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE {
  ?item wdt:P31 wd:Q3624078; wikibase:sitelinks ?sitelinks.
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} ORDER BY DESC(?sitelinks) LIMIT 300`,
  },
  {
    id: 'wd-nobel-physics',
    localId: 'nobel-physics',
    genre: 'Science & Nature',
    icon: '⚛️',
    q: 'Name any scientist who won the Nobel Prize in Physics.',
    hint: 'Over 220 laureates — from Einstein and Marie Curie to Kip Thorne.',
    sparql: `SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE {
  ?item wdt:P31 wd:Q5; wdt:P166 wd:Q38104; wikibase:sitelinks ?sitelinks.
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} ORDER BY DESC(?sitelinks) LIMIT 250`,
  },
  {
    id: 'wd-chemical-elements',
    localId: 'elements',
    genre: 'Science & Nature',
    icon: '🧪',
    q: 'Name any chemical element from the Periodic Table.',
    hint: 'All 118 elements are valid — rarer actinides score huge jumps.',
    sparql: `SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE {
  ?item wdt:P31 wd:Q11344; wikibase:sitelinks ?sitelinks.
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} ORDER BY DESC(?sitelinks) LIMIT 140`,
  },
  {
    id: 'wd-beatles-albums',
    localId: 'beatles-albums',
    genre: 'Music',
    icon: '🎸',
    q: 'Name any studio album by The Beatles.',
    hint: 'From Please Please Me and Rubber Soul to Revolver, Abbey Road, and Let It Be.',
    sparql: `SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE {
  ?item wdt:P31 wd:Q482994; wdt:P175 wd:Q1299; wdt:P7937 wd:Q208569; wikibase:sitelinks ?sitelinks.
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} ORDER BY DESC(?sitelinks) LIMIT 60`,
  },
  {
    id: 'wd-roman-emperors',
    localId: 'roman-emperors',
    genre: 'History & Myth',
    icon: '🏛️',
    q: 'Name any emperor of the Roman Empire.',
    hint: 'Augustus, Nero, Trajan, Marcus Aurelius, Diocletian, Constantine…',
    sparql: `SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE {
  ?item wdt:P31 wd:Q5; wdt:P39 wd:Q842606; wikibase:sitelinks ?sitelinks.
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} ORDER BY DESC(?sitelinks) LIMIT 150`,
  },
  {
    id: 'wd-programming-langs',
    localId: 'programming-languages',
    genre: 'Gaming & Geek',
    icon: '💻',
    q: 'Name any computer programming language.',
    hint: 'From Python, Java, and C++ to Rust, Haskell, Lua, Erlang, or COBOL.',
    sparql: `SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE {
  ?item wdt:P31 wd:Q9143; wikibase:sitelinks ?sitelinks.
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} ORDER BY DESC(?sitelinks) LIMIT 180`,
  },
  {
    id: 'wd-olympic-cities',
    localId: 'olympic-host-cities',
    genre: 'Food & Sports',
    icon: '🏅',
    q: 'Name any city that has hosted the Summer Olympic Games.',
    hint: 'From Athens, London, and Tokyo to Helsinki, Melbourne, or Antwerp.',
    sparql: `SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE {
  ?games wdt:P31 wd:Q159821; wdt:P276 ?item.
  ?item wdt:P31 wd:Q515; wikibase:sitelinks ?sitelinks.
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} ORDER BY DESC(?sitelinks) LIMIT 90`,
  },
];
