/**
 * Cinema banks.
 */

const bestPicture = [
  ['Wings', 100], ['The Broadway Melody', 60], ['All Quiet on the Western Front', 130],
  ['Cimarron', 50], ['Grand Hotel', 80], ['Cavalcade', 55], ['It Happened One Night', 110],
  ['Mutiny on the Bounty', 95], ['The Great Ziegfeld', 55], ['The Life of Emile Zola', 60],
  ['You Can’t Take It with You', 70], ['Gone with the Wind', 200], ['Rebecca', 110],
  ['How Green Was My Valley', 70], ['Mrs. Miniver', 75], ['Casablanca', 210],
  ['Going My Way', 60], ['The Lost Weekend', 70], ['The Best Years of Our Lives', 85],
  ['Gentleman’s Agreement', 65], ['Hamlet', 120], ['All the King’s Men', 70],
  ['All About Eve', 100], ['An American in Paris', 90], ['The Greatest Show on Earth', 55],
  ['From Here to Eternity', 95], ['On the Waterfront', 115], ['Marty', 60],
  ['Around the World in 80 Days', 80], ['The Bridge on the River Kwai', 120], ['Gigi', 60],
  ['Ben-Hur', 135], ['The Apartment', 105], ['West Side Story', 130], ['Lawrence of Arabia', 150],
  ['Tom Jones', 60], ['My Fair Lady', 115], ['The Sound of Music', 150],
  ['A Man for All Seasons', 75], ['In the Heat of the Night', 90], ['Oliver!', 75],
  ['Midnight Cowboy', 100], ['Patton', 95], ['The French Connection', 105],
  ['The Godfather', 200], ['The Sting', 110], ['The Godfather Part II', 175],
  ['One Flew Over the Cuckoo’s Nest', 140], ['Rocky', 150], ['Annie Hall', 120],
  ['The Deer Hunter', 100], ['Kramer vs. Kramer', 95], ['Ordinary People', 70],
  ['Chariots of Fire', 90], ['Gandhi', 115], ['Terms of Endearment', 70], ['Amadeus', 120],
  ['Out of Africa', 80], ['Platoon', 105], ['The Last Emperor', 80], ['Rain Man', 120],
  ['Driving Miss Daisy', 70], ['Dances with Wolves', 100], ['The Silence of the Lambs', 150],
  ['Unforgiven', 120], ['Schindler’s List', 170], ['Forrest Gump', 170], ['Braveheart', 140],
  ['The English Patient', 85], ['Titanic', 195], ['Shakespeare in Love', 90],
  ['American Beauty', 120], ['Gladiator', 160], ['A Beautiful Mind', 115], ['Chicago', 90],
  ['The Lord of the Rings: The Return of the King', 180, ['return of the king', 'lotr return of the king']],
  ['Million Dollar Baby', 95], ['Crash', 75], ['The Departed', 130],
  ['No Country for Old Men', 120], ['Slumdog Millionaire', 120], ['The Hurt Locker', 90],
  ['The King’s Speech', 105], ['The Artist', 85], ['Argo', 105], ['12 Years a Slave', 110],
  ['Birdman', 95], ['Spotlight', 100], ['Moonlight', 105], ['The Shape of Water', 95],
  ['Green Book', 90], ['Parasite', 140], ['Nomadland', 95], ['CODA', 85],
  ['Everything Everywhere All at Once', 130, ['eeaao']], ['Oppenheimer', 165], ['Anora', 90],
];

const pixarFilms = [
  ['Toy Story', 190], ['Finding Nemo', 180], ['The Incredibles', 175], ['WALL-E', 175],
  ['Ratatouille', 175], ['Monsters, Inc.', 170, ['monsters inc']], ['Up', 170],
  ['Toy Story 2', 165], ['Inside Out', 165], ['Toy Story 3', 160], ['Cars', 160],
  ['Coco', 160], ['A Bug’s Life', 150], ['Brave', 140], ['Finding Dory', 130],
  ['Incredibles 2', 130], ['Toy Story 4', 130], ['Monsters University', 120],
  ['Inside Out 2', 120], ['Soul', 120], ['Luca', 110], ['Cars 2', 110], ['Cars 3', 105],
  ['Onward', 100], ['Elemental', 100], ['The Good Dinosaur', 95], ['Lightyear', 95],
  ['Turning Red', 115],
];

const ghibliFilms = [
  ['Spirited Away', 190], ['My Neighbor Totoro', 180], ['Princess Mononoke', 170],
  ['Howl’s Moving Castle', 165], ['Castle in the Sky', 150], ['Nausicaä of the Valley of the Wind', 150, ['nausicaa']],
  ['Kiki’s Delivery Service', 150], ['Grave of the Fireflies', 145], ['Ponyo', 140],
  ['The Wind Rises', 120], ['Porco Rosso', 120], ['The Boy and the Heron', 120],
  ['Whisper of the Heart', 110], ['The Tale of the Princess Kaguya', 110], ['The Cat Returns', 100],
  ['Arrietty', 100], ['Pom Poko', 95], ['Tales from Earthsea', 95],
  ['From Up on Poppy Hill', 95], ['When Marnie Was There', 95], ['Only Yesterday', 90],
  ['The Red Turtle', 85], ['Earwig and the Witch', 70],
];

export const cinemaPrompts = [
  {
    id: 'best-picture',
    genre: 'Pop Culture & Cinema',
    icon: '🏆',
    q: 'Name any film that won the Academy Award for Best Picture.',
    hint: '97 winners, from Wings (1927) to Anora (2024).',
    entities: bestPicture,
  },
  {
    id: 'pixar-films',
    genre: 'Pop Culture & Cinema',
    icon: '🎬',
    q: 'Name any feature film produced by Pixar Animation Studios.',
    hint: 'Toy Story, Finding Nemo, Coco, Ratatouille, Luca, Turning Red…',
    entities: pixarFilms,
  },
  {
    id: 'ghibli-films',
    genre: 'Pop Culture & Cinema',
    icon: '🐉',
    q: 'Name any feature film produced by Studio Ghibli.',
    hint: 'Miyazaki and Takahata classics, from Nausicaä to The Boy and the Heron.',
    entities: ghibliFilms,
  },
];
