/** Gaming & Geek banks. */

const programmingLanguages = [
  ['Python', 190], ['JavaScript', 185, ['js']], ['Java', 180], ['C', 170], ['C++', 165, ['cpp']],
  ['C#', 160, ['csharp', 'c sharp']], ['PHP', 150], ['Go', 145, ['golang']], ['Rust', 150],
  ['Swift', 140], ['TypeScript', 140, ['ts']], ['Ruby', 140], ['Kotlin', 135],
  ['Perl', 130], ['Assembly', 130, ['asm', 'assembler']], ['Haskell', 130],
  ['Scala', 125], ['Lua', 125], ['Lisp', 125], ['Fortran', 125], ['R', 120],
  ['MATLAB', 120], ['COBOL', 120], ['Pascal', 120], ['Objective-C', 115, ['objc']],
  ['Visual Basic', 115, ['vb']], ['Scheme', 110], ['Erlang', 110], ['Elixir', 110],
  ['Dart', 110], ['Prolog', 105], ['Julia', 105], ['Clojure', 100], ['F#', 100],
  ['OCaml', 95], ['Ada', 95], ['Groovy', 90], ['Delphi', 90], ['Scratch', 90],
  ['Zig', 90], ['Solidity', 85], ['D', 80], ['Nim', 80], ['Elm', 80], ['Crystal', 75],
];

const starTrekSeries = [
  ['Star Trek: The Original Series', 185, ['the original series', 'tos', 'star trek tos']],
  ['Star Trek: The Next Generation', 175, ['the next generation', 'tng', 'next generation']],
  ['Star Trek: Deep Space Nine', 165, ['deep space nine', 'ds9']],
  ['Star Trek: Voyager', 160, ['voyager', 'sto voyager']],
  ['Star Trek: Discovery', 140, ['discovery', 'dis']],
  ['Star Trek: Enterprise', 140, ['enterprise', 'ent']],
  ['Star Trek: Picard', 130, ['picard', 'pic']],
  ['Star Trek: The Animated Series', 115, ['the animated series', 'tas']],
  ['Star Trek: Lower Decks', 105, ['lower decks', 'ld']],
  ['Star Trek: Strange New Worlds', 100, ['strange new worlds', 'snw']],
  ['Star Trek: Prodigy', 90, ['prodigy', 'pro']],
];

export const geekPrompts = [
  {
    id: 'programming-languages',
    genre: 'Gaming & Geek',
    icon: '💻',
    q: 'Name any programming language.',
    hint: '45 charted languages — from Python and C++ to Zig, Nim, Elm, or COBOL.',
    entities: programmingLanguages,
  },
  {
    id: 'star-trek-series',
    genre: 'Gaming & Geek',
    icon: '🖖',
    q: 'Name any Star Trek television series.',
    hint: 'Eleven series, from The Original Series (1966) to Strange New Worlds.',
    entities: starTrekSeries,
  },
];
