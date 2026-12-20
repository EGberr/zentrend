"""Watchlist: what Zentrend tracks from day one. Trends found by discovery are added next to it.

The catalogue holds names, spellings and identifiers only. It contains no metric and no judgement:
every number, stage and association shown in the product is computed from collected data.

Wikipedia field: a title is expanded to its other language editions. A leading "=" means the title is a
redirect whose own views are measured on purpose (its target is a broader topic). "fr:Title" names another edition.

Line format: id | English name | French name | Wikipedia (en) | aliases ; separated | image | Open * Facts query | App Store id
"""

from __future__ import annotations

import json
import re

from app import db

SECTORS = {
    "beauty": ("Beauty", "Beauté"),
    "fashion": ("Fashion", "Mode"),
    "food": ("Food & Drink", "Food & boissons"),
    "wellness": ("Wellness", "Bien-être"),
    "tech": ("Tech", "Tech"),
    "play": ("Play & Culture", "Loisirs & culture"),
    "home": ("Home & Lifestyle", "Maison & lifestyle"),
    "mobility": ("Mobility", "Mobilité"),
    "apps": ("Apps & Money", "Applis & argent"),
}

TRENDS = {
    "beauty": """
ceramides|Ceramides|Céramides|Ceramide|ceramide;ceramides;céramides;barrier cream||obf:ceramide|
lip-stain|Lip stain|Encre à lèvres|Lip stain|lip stain;lip tint;peel-off lip;encre à lèvres|||
blush|Blush|Blush|Rouge (cosmetics)|blush makeup;cream blush;liquid blush;blush crème;blush||obf:blush|
mascara|Mascara|Mascara|Mascara|mascara||obf:mascara|
foundation|Skin tint & foundation|Teint léger et fond de teint|Foundation (cosmetics)|skin tint;foundation makeup;fond de teint||obf:foundation|
perfume|Perfume|Parfum|Perfume|perfume;eau de parfum;fragrance layering;parfum||obf:eau de parfum|
solid-perfume|Solid perfume|Parfum solide|Solid perfume|solid perfume;parfum solide|||
dry-shampoo|Dry shampoo|Shampooing sec|Dry shampoo|dry shampoo;shampooing sec||obf:dry shampoo|
keratin|Keratin & bond repair|Kératine et réparation|Keratin|keratin treatment;bond repair;hair bonding;kératine;lissage||obf:keratin|
beard-oil|Beard oil|Huile à barbe|Beard oil|beard oil;huile à barbe||obf:beard oil|
mullet|Mullet|Coupe mulet|Mullet (haircut)|mullet haircut;modern mullet;coupe mulet;mullet|||
safety-razor|Safety razor|Rasoir de sûreté|Safety razor|safety razor;rasoir de sûreté|||
gel-nails|Gel nails|Ongles en gel|Gel nails|gel nails;biab;builder gel;ongles en gel;semi-permanent|||
nail-polish|Nail polish|Vernis à ongles|Nail polish|nail polish;vernis à ongles||obf:nail polish|
teeth-whitening|Teeth whitening|Blanchiment des dents|Tooth whitening|teeth whitening;whitening strips;purple toothpaste;blanchiment des dents||obf:whitening toothpaste|
electric-toothbrush|Electric toothbrush|Brosse à dents électrique|Electric toothbrush|electric toothbrush;brosse à dents électrique|||
tongue-scraper|Tongue scraper|Gratte-langue|Tongue cleaner|tongue scraper;gratte-langue|||
k-beauty|K-beauty|K-beauty|K-beauty|k-beauty;korean skincare;korean beauty;cosmétique coréenne|categories/skincare||
snail-mucin|Snail mucin|Mucine d'escargot|Snail slime|snail mucin;snail slime;bave d'escargot;mucine d'escargot||obf:snail|
pdrn|PDRN skincare|Soins au PDRN|Polydeoxyribonucleotide|pdrn;polynucleotide;salmon dna;salmon sperm facial|products/skincare--barrier-cream|obf:pdrn|
niacinamide|Niacinamide|Niacinamide|Nicotinamide|niacinamide|products/skincare--vitamin-c-serum|obf:niacinamide|
azelaic-acid|Azelaic acid|Acide azélaïque|Azelaic acid|azelaic acid;acide azélaïque|products/skincare--vitamin-c-serum|obf:azelaic|
bakuchiol|Bakuchiol|Bakuchiol|Bakuchiol|bakuchiol|products/skincare--vitamin-c-serum|obf:bakuchiol|
retinol|Retinol|Rétinol|Retinol|retinol;rétinol|products/skincare--vitamin-c-serum|obf:retinol|
tallow-skincare|Beef tallow|Suif de bœuf|Tallow|tallow;beef tallow;suif de bœuf|products/skincare--barrier-cream|obf:tallow|
hypochlorous-acid|Hypochlorous acid spray|Spray à l'acide hypochloreux|Hypochlorous acid|hypochlorous acid;hypochlorous spray;acide hypochloreux|products/skincare--spf-50-fluid|obf:hypochlorous|
red-light-therapy|Red light therapy|Luminothérapie rouge|Low-level laser therapy|red light therapy;led mask;led face mask;masque led|||
sunscreen|Daily sunscreen|Protection solaire quotidienne|Sunscreen|sunscreen;spf 50;spf50;crème solaire|products/skincare--spf-50-fluid|obf:sunscreen|
gua-sha|Gua sha|Gua sha|Gua sha|gua sha|||
press-on-nails|Press-on nails|Faux ongles press-on|Artificial nails|press-on nails;press on nails;faux ongles;gel-x|products/nail-care--press-on-nails|obf:nails|
lip-oil|Lip oil & gloss|Huiles et gloss à lèvres|Lip gloss|lip oil;lip gloss;lip tint;gloss à lèvres;huile à lèvres|products/color-cosmetics--lip-tint|obf:lip gloss|
body-mist|Body mist|Brume parfumée|Body spray|body mist;body spray;fragrance mist;brume parfumée|products/fragrance--discovery-set|obf:body mist|
oud|Oud fragrance|Parfums au oud|Agarwood|oud perfume;oud fragrance;agarwood;parfum oud|products/fragrance--eau-de-parfum||
minoxidil|Minoxidil|Minoxidil|Minoxidil|minoxidil|products/haircare--scalp-serum||
hair-oiling|Rosemary hair oil|Huile de romarin capillaire|Hair oil|hair oil;rosemary oil;hair oiling;huile de romarin|products/haircare--scalp-serum|obf:rosemary|
looksmaxxing|Looksmaxxing|Looksmaxxing|Looksmaxxing|looksmaxxing;looksmaxing|products/mens-grooming--men-moisturiser||
""",
    "fashion": """
baggy-jeans|Baggy jeans|Jean baggy|=Baggy jeans|baggy jeans;wide-leg jeans;barrel jeans;jean baggy;jean large|||
thrift-stores|Thrift stores|Friperies|Charity shop|thrift store;thrifting;thrifted;thrift haul;friperie;friperies|||
air-jordan|Air Jordan|Air Jordan|Air Jordan|air jordan;jordan 1;jordan 4|||
running-shoes|Running shoes|Chaussures de running|=Running shoes|running shoes;super shoes;chaussures de running|||
loafers|Loafers|Mocassins|Slip-on shoe|loafers;penny loafer;mocassins|||
leggings|Leggings|Leggings|Leggings|leggings;flared leggings;yoga pants;legging|||
sports-bras|Sports bras|Brassières de sport|Sports bra|sports bra;brassière de sport|||
hoodies|Hoodies|Sweats à capuche|Hoodie|hoodie;hoodies;sweat à capuche|||
lab-grown-diamonds|Lab-grown diamonds|Diamants de laboratoire|Synthetic diamond|lab-grown diamond;lab grown diamond;lab diamond;diamant de laboratoire|||
piercings|Piercings|Piercings|Body piercing|ear piercing;curated ear;ear stack;piercing|||
tote-bags|Tote bags|Tote bags|Tote bag|tote bag;canvas tote|||
belt-bags|Belt bags|Sacs banane|Fanny pack|belt bag;fanny pack;sac banane|||
bag-charms|Bag charms|Bijoux de sac|=Keychain|bag charm;bag charms;bijou de sac;bijoux de sac;bag clutter|||
sunglasses|Sunglasses|Lunettes de soleil|Sunglasses|sunglasses;lunettes de soleil|||
contact-lenses|Contact lenses|Lentilles de contact|Contact lens|contact lenses;colored contacts;lentilles de contact|||
ballet-flats|Ballet flats|Ballerines|Ballet flat|ballet flat;ballet flats;ballerines|||
adidas-samba|Adidas Samba|Adidas Samba|Adidas Samba|adidas samba;sambas|products/sneakers--terrace-sneaker||
tabi|Tabi shoes|Chaussures Tabi|Tabi|tabi boots;tabi shoes;margiela tabi;tabis|||
mary-janes|Mary Janes|Babies Mary Jane|Mary Jane shoes|mary janes;mary jane shoes;mary jane flats|||
clogs|Clogs|Sabots|Clog|clogs;sabots;birkenstock boston|||
barefoot-shoes|Barefoot shoes|Chaussures barefoot|Minimalist shoe|barefoot shoes;vibram fivefingers;minimalist shoes;chaussures barefoot|products/sneakers--running-shoe||
jorts|Jorts|Jorts|Jorts|jorts|products/fast-fashion--wide-leg-jeans||
capri-pants|Capri pants|Pantacourts|Capri pants|capri pants;capris;pantacourt|products/fast-fashion--wide-leg-jeans||
gorpcore|Gorpcore|Gorpcore|Gorpcore|gorpcore|categories/athleisure||
quiet-luxury|Quiet luxury|Luxe discret|Quiet luxury|quiet luxury;old money style;luxe discret|products/secondhand-fashion--preloved-designer||
y2k-fashion|Y2K fashion|Mode Y2K|Y2K aesthetic|y2k fashion;y2k aesthetic;y2k style;mode y2k|products/fast-fashion--going-out-top||
cowboy-boots|Cowboy boots|Santiags|Cowboy boot|cowboy boots;western boots;santiags|||
polka-dots|Polka dots|Pois|Polka dot|polka dot;polka dots;imprimé pois|||
upcycled-fashion|Upcycled fashion|Mode upcyclée|Upcycling|upcycled fashion;upcycling;upcycled clothing;mode upcyclée|products/secondhand-fashion--thrifted-denim||
vintage-clothing|Vintage clothing|Vêtements vintage|Vintage clothing|vintage clothing;thrifted;thrift haul;vêtements vintage;friperie|products/secondhand-fashion--vintage-jacket||
football-shirts|Football shirts as fashion|Maillots de foot en mode||blokecore;football shirt fashion;vintage football shirt;maillot de foot vintage|||
permanent-jewelry|Permanent jewelry|Bijoux permanents|=Permanent jewelry|permanent jewelry;permanent jewellery;bijoux permanents|products/demi-fine-jewelry--layered-necklace||
charm-bracelets|Charm bracelets|Bracelets à breloques|Charm bracelet|charm bracelet;italian charm;bag charm;bracelet à breloques|products/demi-fine-jewelry--stacking-rings||
bloomers|Lace bloomers|Bloomers en dentelle|Bloomers|bloomers;bloomer pants|||
kitten-heels|Kitten heels|Petits talons|Kitten heel|kitten heel;kitten heels;petits talons|||
waist-chains|Waist chains|Chaînes de taille|Belly chain|waist chain;belly chain;waist beads;chaîne de taille|||
neck-scarves|Neck scarves|Foulards|Neckerchief|neck scarf;neckerchief;foulard|||
""",
    "food": """
pre-workout|Pre-workout|Pre-workout|Pre-workout|pre-workout;preworkout;dry scooping||off:"pre workout"|
meat-alternatives|Meat alternatives|Alternatives à la viande|Meat alternative|plant-based meat;meat alternative;plant-based burger;vegan burger;steak végétal||off:"plant based burger"|
tempeh|Tempeh|Tempeh|Tempeh|tempeh||off:tempeh|
iced-coffee|Iced coffee|Café glacé|Iced coffee|iced coffee;iced latte;café glacé;latte glacé||off:"iced coffee"|
skyr|Skyr & high-protein yogurt|Skyr et yaourts protéinés|Skyr|skyr;high-protein yogurt;protein yogurt;yaourt protéiné||off:skyr|
croissants|Viral croissants|Croissants viraux|Croissant|crookie;flat croissant;viral croissant;croissant|||
ramen|Ramen|Ramen|Ramen|ramen||off:ramen|
sushi|Sushi|Sushi|Sushi|sushi|||
sober-curious|Sober curious|Sobriété choisie|Sober curious|sober curious;sober-curious;dry january;alcohol-free lifestyle|||
hard-seltzer|Hard seltzer & canned cocktails|Cocktails en canette|Hard seltzer|hard seltzer;canned cocktail;rtd cocktail;cocktail en canette||off:"hard seltzer"|
uber-eats|Uber Eats|Uber Eats|Uber Eats|uber eats;ubereats|||1058959277
doordash|DoorDash|DoorDash|DoorDash|doordash|||719972451
deliveroo|Deliveroo|Deliveroo|Deliveroo|deliveroo|||1001501844
kefir|Kefir|Kéfir|Kefir|kefir;kéfir||off:kefir|
coconut-water|Coconut water|Eau de coco|Coconut water|coconut water;eau de coco||off:"coconut water"|
matcha|Matcha|Matcha|Matcha|matcha|products/specialty-coffee--matcha-latte|off:matcha|
hojicha|Hojicha|Hojicha|Hōjicha|hojicha||off:hojicha|
dubai-chocolate|Dubai chocolate|Chocolat de Dubaï|Dubai chocolate|dubai chocolate;chocolat de dubai;chocolat dubaï;dubai schokolade||off:"dubai chocolate"|
ube|Ube|Ube|=Ube|ube latte;ube halaya;ube dessert;ube matcha;ube cake||off:ube|
pistachio|Pistachio everything|Pistache partout|Pistachio|pistachio cream;pistachio;crème de pistache;pistache||off:pistachio|
bubble-tea|Bubble tea|Bubble tea|Bubble tea|bubble tea;boba;thé aux perles||off:"bubble tea"|
kombucha|Kombucha|Kombucha|Kombucha|kombucha|products/functional-beverages--kombucha|off:kombucha|
prebiotic-soda|Prebiotic soda|Sodas prébiotiques|Poppi (drink)|prebiotic soda;olipop;poppi soda;soda prébiotique|products/functional-beverages--prebiotic-soda|off:prebiotic|
electrolytes|Electrolyte drinks|Boissons aux électrolytes|=Electrolyte drink|electrolyte drink;electrolytes;electrolyte powder;boisson électrolytes|products/functional-beverages--electrolyte-mix|off:electrolyte|
energy-drinks|Energy drinks|Boissons énergisantes|Energy drink|energy drink;energy drinks;boisson énergisante|products/energy-drinks--zero-sugar-can|off:"energy drink"|
yerba-mate|Yerba mate|Yerba maté|Yerba mate|yerba mate;yerba maté||off:"yerba mate"|
cold-brew|Cold brew coffee|Café cold brew|Cold brew coffee|cold brew|products/specialty-coffee--iced-latte|off:"cold brew"|
non-alcoholic-beer|Alcohol-free beer|Bière sans alcool|=Non-alcoholic beer|non-alcoholic beer;alcohol-free beer;na beer;bière sans alcool|products/low-no-alcohol--na-beer|off:"alcohol free beer"|
mocktails|Mocktails|Mocktails|=Mocktail|mocktail;mocktails|products/low-no-alcohol--mocktail|off:mocktail|
spritz|Hugo spritz|Hugo spritz|Hugo (cocktail)|hugo spritz;hugo cocktail|products/low-no-alcohol--na-spirit||
protein-snacks|High-protein snacks|Snacks protéinés|Protein bar|protein bar;protein snack;high protein snack;protein yogurt;barre protéinée|products/better-for-you-snacks--protein-bar|off:"protein bar"|
cottage-cheese|Cottage cheese|Cottage cheese|Cottage cheese|cottage cheese|products/better-for-you-snacks--high-protein-yogurt|off:"cottage cheese"|
kimchi|Kimchi|Kimchi|Kimchi|kimchi||off:kimchi|
gochujang|Gochujang|Gochujang|Gochujang|gochujang||off:gochujang|
buldak|Buldak ramen|Ramen Buldak|Buldak|buldak;fire noodles;samyang noodles||off:buldak|
tteokbokki|Tteokbokki|Tteokbokki|Tteokbokki|tteokbokki||off:tteokbokki|
mochi|Mochi|Mochi|Mochi|mochi ice cream;mochi;mochis||off:mochi|
tinned-fish|Tinned fish|Conserves de poisson|Canned fish|tinned fish;sardine girl;conserves de poisson||off:"tinned fish"|
chia|Chia seeds|Graines de chia|Chia seed|chia seed;chia seeds;chia pudding;graines de chia||off:chia|
sea-moss|Sea moss|Sea moss|Chondrus crispus|sea moss||off:"sea moss"|
oat-milk|Oat milk|Lait d'avoine|Oat milk|oat milk;lait d'avoine|products/plant-based-food--oat-milk|off:"oat milk"|
tofu|Tofu|Tofu|Tofu|tofu|products/plant-based-food--tofu|off:tofu|
smash-burger|Smash burgers|Smash burgers|Smash burger|smash burger;smashburger;smash burgers|products/food-delivery--burger-order||
swedish-candy|Swedish candy|Bonbons suédois|=Pick and mix|swedish candy;bonbons suédois;bubs candy;pick and mix||off:bubs|
fibre|Fibermaxxing|Fibermaxxing|Dietary fiber|fibermaxxing;fibremaxxing;high fiber;high fibre;riche en fibres|categories/better-for-you-snacks|off:"high fibre"|
dirty-soda|Dirty soda|Dirty soda|Dirty soda|dirty soda|||
hot-honey|Hot honey|Hot honey|Hot honey|hot honey|||
shirley-temple|Shirley Temple|Shirley Temple|Shirley Temple (drink)|shirley temple drink;dirty shirley|||
japanese-cheesecake|Japanese cheesecake|Cheesecake japonais|Japanese cheesecake|japanese cheesecake;cheesecake japonais|||
malatang|Malatang|Malatang|Malatang|malatang|||
""",
    "wellness": """
calisthenics|Calisthenics|Callisthénie|Calisthenics|calisthenics;callisthénie;street workout|||
bouldering|Bouldering|Escalade de bloc|Bouldering|bouldering;climbing gym;escalade de bloc|||
hiking|Hiking|Randonnée|Hiking|hiking;randonnée|||
mindfulness|Mindfulness apps|Applis de méditation|Mindfulness|meditation app;mindfulness;headspace;calm app;appli de méditation|||
diary-journaling|Journaling|Journaling|Diary|journaling;gratitude journal;journal intime|||
massage-guns|Massage guns|Pistolets de massage|Massage gun|massage gun;theragun;pistolet de massage|||
melatonin|Melatonin & sleepmaxxing|Mélatonine et sleepmaxxing|Melatonin|melatonin;sleepmaxxing;sleepy girl mocktail;mélatonine||off:melatonin|
menstrual-cups|Menstrual cups|Coupes menstruelles|Menstrual cup|menstrual cup;coupe menstruelle;cup menstruelle|||
period-underwear|Period underwear|Culottes menstruelles|=Period underwear|period underwear;period panties;culotte menstruelle|||
tampons|Tampons|Tampons|Tampon|organic tampon;tampons|||
creatine|Creatine|Créatine|Creatine|creatine;créatine||off:creatine|
magnesium|Magnesium glycinate|Magnésium glycinate|Magnesium glycinate|magnesium glycinate;magnesium supplement;sleepy girl mocktail;magnésium bisglycinate|products/supplements--magnesium|off:"magnesium glycinate"|
ashwagandha|Ashwagandha|Ashwagandha|Withania somnifera|ashwagandha||off:ashwagandha|
lions-mane|Lion's mane|Crinière de lion|Hericium erinaceus|lion's mane;lions mane;mushroom coffee;functional mushrooms|categories/supplements|off:"lion's mane"|
collagen|Collagen supplements|Compléments au collagène|Collagen|collagen powder;collagen supplement;collagen peptides;collagène|categories/supplements|off:collagen|
whey|Whey protein|Protéine whey|Whey protein|whey protein;protein powder;clear whey;protéine en poudre|products/supplements--protein-powder|off:whey|
berberine|Berberine|Berbérine|Berberine|berberine;berbérine||off:berberine|
pilates|Pilates|Pilates|Pilates|pilates;reformer pilates;wall pilates|products/gym-fitness--pilates-class||
hyrox|Hyrox|Hyrox|Hyrox|hyrox|products/gym-fitness--budget-gym||
padel|Padel|Padel|Padel|padel|||
pickleball|Pickleball|Pickleball|Pickleball|pickleball|||
run-clubs|Run clubs|Clubs de running|Running club|run club;running club;run clubs;club de running|products/athleisure--run-club-shorts||
cold-plunge|Cold plunge|Bains froids|Ice bath|cold plunge;ice bath;bain froid|||
sauna|Sauna|Sauna|Sauna|sauna|||
mouth-taping|Mouth taping|Mouth taping|Mouth taping|mouth tape;mouth taping|products/sleep-products--mouth-tape||
weighted-vest|Weighted vests|Gilets lestés|Weighted clothing|weighted vest;weighted vests;gilet lesté|products/gym-fitness--budget-gym||
breathwork|Breathwork|Respiration guidée||breathwork|categories/mental-wellness-apps||
digital-detox|Digital detox|Détox numérique|Digital detox|digital detox;détox numérique;phone-free|||
strength-training|Strength training|Musculation|Strength training|strength training;weight training;lifting weights;musculation|||
interval-walking|Interval walking|Marche fractionnée|Interval walking training|interval walking;japanese walking;marche japonaise|||
""",
    "tech": """
iphone|iPhone|iPhone|IPhone|iphone|||
foldable-phones|Foldable phones|Téléphones pliants|Foldable smartphone|foldable phone;flip phone;galaxy z flip;téléphone pliant|||
refurbished-phones|Refurbished phones|Téléphones reconditionnés|=Back Market|refurbished phone;refurbished iphone;back market;téléphone reconditionné;smartphone reconditionné|||
noise-cancelling|Noise-cancelling headphones|Casques à réduction de bruit|Noise-cancelling headphones|noise-cancelling headphones;noise cancelling;over-ear headphones;casque à réduction de bruit|||
ipod|iPod|iPod|IPod|ipod|||
steam-deck|Steam Deck|Steam Deck|Steam Deck|steam deck|||
ps5|PlayStation 5|PlayStation 5|PlayStation 5|playstation 5;ps5|||
smartwatches|Smartwatches|Montres connectées|Smartwatch|smartwatch;smart watch;apple watch;montre connectée|||
action-cameras|Action cameras|Caméras d'action|Action camera|action camera;gopro;insta360;dji osmo;caméra d'action|||
smart-speakers|Smart speakers|Enceintes connectées|Smart speaker|smart speaker;enceinte connectée|||
chatgpt|ChatGPT|ChatGPT|ChatGPT|chatgpt|||6448311069
vibe-coding|Vibe coding|Vibe coding|Vibe coding|vibe coding;vibecoding|||
claude-ai|Claude|Claude|Claude (language model)|claude ai;anthropic claude|||6473753684
gemini-ai|Gemini|Gemini|Google Gemini|google gemini;gemini app|||6477489729
smart-rings|Smart rings|Bagues connectées|Smart ring|smart ring;oura ring;bague connectée|products/wearables--smart-ring||
smart-glasses|Smart glasses|Lunettes connectées|Smartglasses|smart glasses;ray-ban meta;meta glasses;lunettes connectées|||
compact-cameras|Compact digital cameras|Appareils photo compacts|Point-and-shoot camera|point and shoot;digicam;compact camera;powershot;fujifilm x100vi;appareil photo compact|products/creator-gear--compact-camera||
instant-cameras|Instant cameras|Appareils photo instantanés|Instant camera|instax;polaroid camera;instant camera|categories/creator-gear||
film-photography|Film photography|Photo argentique|=Film photography|film photography;35mm film;disposable camera;photo argentique|categories/creator-gear||
dumbphones|Dumbphones|Dumbphones|Feature phone|dumbphone;dumb phone;feature phone;light phone|||
e-readers|E-readers|Liseuses|E-reader|kindle;e-reader;kobo;liseuse|products/books--e-reader||
handheld-gaming|Handheld gaming|Consoles portables|Handheld game console|steam deck;handheld gaming;retro handheld;rog ally;console portable|products/mobile-gaming--game-subscription||
switch-2|Nintendo Switch 2|Nintendo Switch 2|Nintendo Switch 2|nintendo switch 2;switch 2|products/gaming-hardware--console||
mechanical-keyboards|Mechanical keyboards|Claviers mécaniques|=Mechanical keyboard|mechanical keyboard;custom keyboard;clavier mécanique|products/gaming-hardware--mechanical-keyboard||
open-earbuds|Open-ear earbuds|Écouteurs open-ear|=Bone conduction headphones|open-ear earbuds;open ear headphones;bone conduction|||
cd-players|CD revival|Retour du CD|Compact disc|cd player;cd collection;compact disc;lecteur cd|||
3d-printing|Home 3D printing|Impression 3D à la maison|3D printing|3d printer;3d printing;bambu lab;impression 3d|||
ai-companions|AI companions|Compagnons IA|Artificial human companion|ai companion;ai girlfriend;ai boyfriend;character.ai;compagnon ia|||
e-bikes|E-bikes|Vélos électriques|E-bike|e-bike;ebike;electric bike;vélo électrique|products/micromobility--own-ebike||
iphone-duo|iPhone Duo|iPhone Duo|IPhone Duo|iphone duo;iphone fold|||
nex-playground|Nex Playground|Nex Playground|Nex Playground|nex playground|||
""",
    "play": """
spotify|Spotify|Spotify|Spotify|spotify|||324684580
apple-music|Apple Music|Apple Music|Apple Music|apple music|||
cassettes|Cassettes|Cassettes|Cassette tape|cassette tape;cassette tapes;cassettes audio|||
anime|Anime|Animés japonais|Anime|anime|||
k-dramas|K-dramas|K-dramas|Korean drama|k-drama;kdrama;k-dramas;korean drama|||
micro-dramas|Vertical micro-dramas|Micro-dramas verticaux|Duanju|micro-drama;microdrama;vertical drama;duanju;reelshort|||
roblox|Roblox|Roblox|Roblox|roblox|||431946152
fortnite|Fortnite|Fortnite|Fortnite|fortnite|||
gacha-games|Gacha games|Jeux gacha|Gacha game|gacha;genshin impact;gacha game|||
minecraft|Minecraft|Minecraft|Minecraft|minecraft|||
concerts|Concerts|Concerts|Concert|concert tickets;concert tour;billet de concert|||
music-festivals|Music festivals|Festivals de musique|Music festival|music festival;coachella;festival de musique|||
karaoke|Karaoke|Karaoké|Karaoke|karaoke;karaoké|||
sober-raves|Coffee raves & daytime parties|Coffee raves et fêtes en journée|Rave|coffee rave;sober rave;daytime party;daycap;coffee party|||
manga|Manga|Manga|Manga|manga|||
audiobooks|Audiobooks|Livres audio|Audiobook|audiobook;audiobooks;livre audio|||
one-piece-cards|One Piece cards|Cartes One Piece|=One Piece Card Game|one piece card game;one piece tcg;cartes one piece|||
pottery|Pottery|Poterie|Pottery|pottery class;pottery;poterie;cours de poterie|||
hostels|Hostels|Auberges de jeunesse|Hostel|hostel;backpacking;auberge de jeunesse|||
interrail|Interrail|Interrail|Interrail|interrail;eurail|||
solo-travel|Solo travel|Voyage en solo|=Solo travel|solo travel;solo trip;voyage en solo;voyager seule|||
labubu|Labubu|Labubu|Labubu|labubu;labubus|||
blind-boxes|Blind boxes|Blind boxes|=Blind bag|blind box;blind boxes;blind bag|||
sonny-angel|Sonny Angel|Sonny Angel|Sonny Angel|sonny angel;sonny angels;smiski|||
jellycat|Jellycat|Jellycat|Jellycat|jellycat;jellycats|||
squishmallows|Squishmallows|Squishmallows|Squishmallows|squishmallow;squishmallows|||
pokemon-cards|Pokémon cards|Cartes Pokémon|Pokémon Trading Card Game|pokemon cards;pokémon cards;pokemon tcg;pokémon tcg;cartes pokémon|products/collectibles--trading-cards||
lego-adults|LEGO for adults|LEGO pour adultes|Lego|lego botanicals;lego set;lego icons|||
booktok|BookTok|BookTok|BookTok|booktok|products/books--special-edition||
romantasy|Romantasy|Romantasy|Romantic fantasy|romantasy|products/books--paperback||
vinyl-records|Vinyl records|Disques vinyles|Vinyl revival|vinyl record;vinyl records;record player;disque vinyle;vinyles|||
crochet|Crochet|Crochet|Crochet|crochet;crocheting|||
mahjong|Mahjong|Mahjong|Mahjong|mahjong;mah jongg|||
colouring-books|Colouring books|Coloriage pour adultes|Coloring book|coloring book;colouring book;adult coloring;coloriage|||
junk-journaling|Junk journaling|Junk journaling|Scrapbooking|junk journal;junk journaling;scrapbooking|products/mental-wellness-apps--journaling-app||
film-clubs|Letterboxd culture|Culture Letterboxd|Letterboxd|letterboxd|categories/video-streaming||1054271011
gta-6|Grand Theft Auto VI|Grand Theft Auto VI|Grand Theft Auto VI|gta vi;gta 6;gta6;gtavi;grand theft auto vi;grand theft auto 6|||
zelda-oot|Zelda: Ocarina of Time|Zelda: Ocarina of Time|The Legend of Zelda: Ocarina of Time (2026 video game)|ocarina of time|||
cod-mw4|Call of Duty: Modern Warfare 4|Call of Duty: Modern Warfare 4|Call of Duty: Modern Warfare 4|modern warfare 4;call of duty|||
ea-fc-27|EA Sports FC 27|EA Sports FC 27|EA Sports FC 27|ea sports fc;ea fc 27;fc 27|||
pokopia|Pokémon Pokopia|Pokémon Pokopia|Pokémon Pokopia|pokopia|||
arc-raiders|ARC Raiders|ARC Raiders|ARC Raiders|arc raiders|||
brawl-stars|Brawl Stars|Brawl Stars|Brawl Stars|brawl stars|||
heated-rivalry|Heated Rivalry|Heated Rivalry|Heated Rivalry|heated rivalry|||
the-odyssey|The Odyssey|L'Odyssée|The Odyssey (2026 film)|nolan's the odyssey;the odyssey film;odyssey movie|||
kpop-demon-hunters|KPop Demon Hunters|KPop Demon Hunters|KPop Demon Hunters|kpop demon hunters;k-pop demon hunters|||
bad-bunny|Bad Bunny|Bad Bunny|Bad Bunny|bad bunny|||
jul|Jul|Jul|Jul (rapper)|rappeur jul|||
theodora|Theodora|Theodora|Theodora (singer)|theodora melodrama;disiz|||
katseye|Katseye|Katseye|Katseye|katseye|||
needoh|NeeDoh & squishies|NeeDoh et squishies|NeeDoh|needoh;squishy;squishies;squishys|||
disney-lorcana|Disney Lorcana|Disney Lorcana|Disney Lorcana|lorcana|||
fourth-wing|Fourth Wing|Fourth Wing|Fourth Wing|fourth wing;onyx storm;rebecca yarros|||
acotar|A Court of Thorns and Roses|A Court of Thorns and Roses|A Court of Thorns and Roses|acotar;court of thorns and roses;sarah j. maas|||
knitting|Knitting|Tricot|Knitting|knitting;tricot;knitting kit|||
needlepoint|Needlepoint|Canevas|Needlepoint|needlepoint;canevas|||
birdwatching|Birdwatching|Observation des oiseaux|Birdwatching|birdwatching;birding;birdwatcher|||
""",
    "home": """
lava-lamps|Lava lamps|Lampes à lave|Lava lamp|lava lamp;mushroom lamp;lampe à lave;lampe champignon|||
dopamine-decor|Dopamine decor|Déco dopamine|=Maximalism|dopamine decor;maximalist decor;cluttercore;déco dopamine|||
monstera|Monstera|Monstera|Monstera deliciosa|monstera|||
pothos|Pothos|Pothos|Epipremnum aureum|pothos|||
incense|Incense|Encens|Incense|incense;encens|||
aroma-diffusers|Aroma diffusers|Diffuseurs de parfum|=Aroma lamp|aroma diffuser;reed diffuser;essential oil diffuser;diffuseur de parfum|||
ice-cream-makers|Ice cream makers|Machines à glace|Ice cream maker|ice cream maker;ninja creami;machine à glace|||
rice-cookers|Rice cookers|Cuiseurs à riz|Rice cooker|rice cooker;cuiseur à riz|||
sofas|Sofas|Canapés|Couch|sofa;modular sofa;cloud couch;canapé|||
standing-desks|Standing desks|Bureaux assis-debout|Standing desk|standing desk;desk setup;bureau assis-debout|||
bean-bags|Bean bags|Poufs|Bean bag chair|bean bag;bean bag chair;pouf|||
pet-food|Pet food|Alimentation animale|Pet food|pet food;fresh dog food;croquettes|||
pet-insurance|Pet insurance|Assurance animaux|Pet insurance|pet insurance;assurance chien;assurance animaux|||
pet-strollers|Pet strollers|Poussettes pour chien|=Pet stroller|pet stroller;dog stroller;poussette pour chien|||
air-fryer|Air fryers|Air fryers|=Air fryer|air fryer;airfryer|products/small-appliances--air-fryer||
home-espresso|Home espresso|Espresso à la maison|Espresso machine|espresso machine;home espresso;machine à espresso|products/small-appliances--espresso-machine||
robot-vacuums|Robot vacuums|Aspirateurs robots|Robotic vacuum cleaner|robot vacuum;roomba;roborock;aspirateur robot|||
reusable-tumblers|Statement tumblers|Gourdes statement|Stanley (drinkware company)|stanley cup tumbler;stanley tumbler;stanley quencher;owala|products/functional-beverages--electrolyte-mix||
houseplants|Houseplants|Plantes d'intérieur|Houseplant|houseplant;houseplants;indoor plants;plantes d'intérieur|products/houseplants--monstera||
scented-candles|Scented candles|Bougies parfumées|Candle|scented candle;scented candles;bougie parfumée|products/candles-home-fragrance--scented-candle||
mid-century|Mid-century interiors|Déco mid-century|Mid-century modern|mid-century modern;mid century furniture;space age design|products/furniture--secondhand-armchair||
led-lighting|Ambient LED lighting|Éclairage LED d'ambiance|LED strip light|led strip;led strip lights;sunset lamp;ruban led|products/smart-home--led-strip||
weighted-blankets|Weighted blankets|Couvertures lestées|Weighted blanket|weighted blanket;couverture lestée|products/home-decor--throw-blanket||
van-life|Van life|Van life|Van-dwelling|van life;vanlife|||
night-trains|Night trains|Trains de nuit|=Sleeper train|night train;sleeper train;train de nuit|||
""",
    "apps": """
bereal|BeReal|BeReal|BeReal|bereal|||1459645446
klarna-app|Klarna|Klarna|Klarna|klarna|||1115120118
afterpay|Afterpay|Afterpay|Afterpay|afterpay;clearpay|||
etf|ETFs|ETF|Exchange-traded fund|etf;etfs;index fund;fonds indiciel|||
bitcoin|Bitcoin|Bitcoin|Bitcoin|bitcoin|||
trade-republic|Trade Republic|Trade Republic|Trade Republic|trade republic|||1410703839
robinhood|Robinhood|Robinhood|Robinhood Markets|robinhood app;robinhood markets|||938003185
online-courses|Online courses|Cours en ligne|Massive open online course|online course;coursera;udemy;mooc;cours en ligne|||
anki|Anki & study apps|Anki et applis de révision|Anki (software)|anki deck;anki;study app;studytok;appli de révision|||
vinted|Vinted|Vinted|Vinted|vinted|categories/secondhand-fashion||632064380
depop|Depop|Depop|Depop|depop|products/secondhand-fashion--vintage-jacket||518684914
whatnot|Live shopping (Whatnot)|Live shopping (Whatnot)|Whatnot|whatnot app;live shopping;whatnot live|||1488269261
tiktok-shop|TikTok Shop|TikTok Shop|TikTok Shop|tiktok shop|||
temu|Temu|Temu|Temu|temu|||1641486558
shein|Shein|Shein|Shein|shein|categories/fast-fashion||878577184
bnpl|Buy now, pay later|Paiement fractionné|Buy now, pay later|buy now pay later;bnpl;klarna;paiement en plusieurs fois;paiement fractionné|products/bnpl--pay-in-3||
duolingo|Duolingo|Duolingo|Duolingo|duolingo|products/online-learning--language-app||570060128
strava|Strava|Strava|Strava|strava|||426826309
partiful|Partiful|Partiful|Partiful|partiful|categories/live-events||1662982304
too-good-to-go|Too Good To Go|Too Good To Go|Too Good To Go|too good to go;tgtg|||1060683933
yuka|Yuka|Yuka|fr:Yuka (application)|yuka app;yuka|||1092799236
locket|Locket Widget|Locket Widget||locket widget|||1600525061
substack|Substack|Substack|Substack|substack|||1581650857
revolut|Revolut|Revolut|Revolut|revolut|||932493382
threads|Threads|Threads|Threads (social network)|threads app;meta threads|||
capcut|CapCut|CapCut|CapCut|capcut|||
prediction-markets|Prediction markets|Marchés de prédiction|Prediction market|prediction market;polymarket;kalshi;marché de prédiction|||
""",
    "mobility": """
electric-cars|Electric cars|Voitures électriques|Electric car|electric car;electric vehicle;voiture électrique|||
byd|BYD|BYD|BYD Auto|byd auto;byd dolphin;byd seagull|||
tesla|Tesla|Tesla|Tesla, Inc.|tesla;model 3;model y|||
used-cars|Used cars|Voitures d'occasion|Used car|used car;first car;voiture d'occasion;première voiture|||
hybrid-cars|Hybrid cars|Voitures hybrides|Hybrid electric vehicle|hybrid car;plug-in hybrid;voiture hybride|||
classic-cars|Youngtimers & classic cars|Youngtimers et voitures anciennes|Classic car|youngtimer;classic car;voiture ancienne;youngtimers|||
uber|Uber|Uber|Uber|uber ride;uber driver;uber|||368677368
bolt|Bolt|Bolt|Bolt (company)|bolt app;bolt taxi|||675033630
blablacar|BlaBlaCar|BlaBlaCar|BlaBlaCar|blablacar;carpooling;covoiturage|||341329033
robotaxis|Robotaxis|Robotaxis|Robotaxi|robotaxi;waymo;robotaxis|||
e-scooters|E-scooters|Trottinettes électriques|Motorized scooter|e-scooter;electric scooter;trottinette électrique|||
bike-sharing|Bike sharing|Vélos en libre-service|Bicycle-sharing system|bike sharing;bike share;lime bike;vélo en libre-service;vélib|||
renault-5|Renault 5|Renault 5|Renault 5 E-Tech|renault 5;r5 e-tech|||
""",
}

# id | name | Wikipedia (en) | aliases. Brands are matched in documents; links to trends are computed, never declared.
BRANDS = {
    "beauty": """rhode|Rhode|Rhode (brand)|rhode skin;rhode beauty
rare-beauty|Rare Beauty|Rare Beauty|
fenty|Fenty Beauty|Fenty Beauty|fenty
elf|e.l.f. Beauty|E.l.f.|e.l.f.;elf beauty;elf cosmetics
sephora|Sephora|Sephora|
ulta|Ulta Beauty|Ulta Beauty|ulta
loreal|L'Oréal|L'Oréal|l'oréal;l'oreal;loreal
estee-lauder|Estée Lauder|Estée Lauder Companies|estée lauder;estee lauder
cerave|CeraVe|CeraVe|
la-roche-posay|La Roche-Posay|La Roche-Posay|
the-ordinary|The Ordinary||deciem
glossier|Glossier|Glossier|
cosrx|COSRX||
laneige|Laneige|Laneige|
drunk-elephant|Drunk Elephant|Drunk Elephant|
charlotte-tilbury|Charlotte Tilbury|Charlotte Tilbury Beauty|
medicube|Medicube||
maybelline|Maybelline|Maybelline New York|
olive-young|Olive Young|Olive Young|
sol-de-janeiro|Sol de Janeiro||
bath-body-works|Bath & Body Works|Bath & Body Works|bath and body works
nyx|NYX|NYX Professional Makeup|nyx professional;nyx cosmetics""",
    "fashion": """nike|Nike|Nike, Inc.|
adidas|Adidas|Adidas|
new-balance|New Balance|New Balance|
zara|Zara|Zara (retailer)|
hm|H&M|H&M|h & m
uniqlo|Uniqlo|Uniqlo|
skims|Skims|Skims|
lululemon|Lululemon|Lululemon|
alo|Alo Yoga|Alo Yoga|alo yoga
birkenstock|Birkenstock|Birkenstock|
crocs|Crocs|Crocs|
ugg|UGG|UGG (brand)|
salomon|Salomon|Salomon Group|
asics|Asics|Asics|
on-running|On|On (company)|on running;on holding
hoka|Hoka|Hoka|hoka one one
gap|Gap|Gap Inc.|gap inc;gap inc.
levis|Levi's|Levi Strauss & Co.|levi's;levi strauss
miu-miu|Miu Miu|Miu Miu|
coach|Coach|Coach New York|tapestry's coach;coach bag;coach bags
puma|Puma|Puma (brand)|
primark|Primark|Primark|
asos|ASOS|ASOS plc|
abercrombie|Abercrombie & Fitch|Abercrombie & Fitch|abercrombie
american-eagle|American Eagle|American Eagle Outfitters|
onitsuka|Onitsuka Tiger|Onitsuka Tiger|
bershka|Bershka|Bershka|
pull-bear|Pull&Bear|Pull&Bear|pull & bear;pull and bear
zalando|Zalando|Zalando|
urban-outfitters|Urban Outfitters|Urban Outfitters|
brandy-melville|Brandy Melville|Brandy Melville|
edikted|Edikted||
fashion-nova|Fashion Nova|Fashion Nova|
stockx|StockX|StockX|
vans|Vans|Vans|
pandora|Pandora|Pandora (jewelry)|pandora jewelry;pandora jewellery
saucony|Saucony|Saucony|saucony
free-people|Free People|Free People|
arcteryx|Arc'teryx|Arc'teryx|arcteryx
vuori|Vuori|Vuori|
""",
    "food": """starbucks|Starbucks|Starbucks|
dunkin|Dunkin'|Dunkin' Donuts|dunkin;dunkin'
red-bull|Red Bull|Red Bull|
monster|Monster Energy|Monster Energy|
celsius|Celsius|Celsius Holdings|celsius holdings;celsius energy
coca-cola|Coca-Cola|The Coca-Cola Company|coca cola;coke
pepsico|PepsiCo|PepsiCo|pepsi
poppi|Poppi|Poppi (drink)|
olipop|Olipop|Olipop|
lindt|Lindt|Lindt|
oatly|Oatly|Oatly|
chobani|Chobani|Chobani|
heineken|Heineken|Heineken|
mcdonalds|McDonald's|McDonald's|mcdonald's;mcdonalds
chipotle|Chipotle|Chipotle Mexican Grill|
nestle|Nestlé|Nestlé|nestlé;nestle
danone|Danone|Danone|
unilever|Unilever|Unilever|
mars|Mars|Mars Inc.|mars inc;mars wrigley
athletic-brewing|Athletic Brewing|Athletic Brewing Company|
samyang|Samyang|Samyang Foods|""",
    "wellness": """oura|Oura|Oura Health|oura ring
whoop|Whoop|Whoop (company)|whoop band
gymshark|Gymshark|Gymshark|
peloton|Peloton|Peloton Interactive|
myprotein|Myprotein|Myprotein|
huel|Huel|Huel|
ag1|AG1|AG1 (company)|athletic greens
liquid-iv|Liquid I.V.||
headspace|Headspace|Headspace (company)|
hims|Hims & Hers|Hims & Hers Health|hims & hers;hims and hers""",
    "tech": """apple|Apple|Apple Inc.|iphone;airpods;apple watch
samsung|Samsung|Samsung Electronics|galaxy ring
meta|Meta|Meta Platforms|ray-ban meta;meta platforms;instagram
nintendo|Nintendo|Nintendo|
sony|Sony|Sony|playstation
fujifilm|Fujifilm|Fujifilm|
canon|Canon|Canon Inc.|canon powershot
dyson|Dyson|Dyson (company)|
bose|Bose|Bose (brand)|
amazon|Amazon|Amazon (company)|kindle
google|Google|Google|
garmin|Garmin|Garmin|""",
    "play": """pop-mart|Pop Mart|Pop Mart|popmart
lego|LEGO|The Lego Group|
mattel|Mattel|Mattel|
hasbro|Hasbro|Hasbro|
pokemon|Pokémon|The Pokémon Company|pokémon;pokemon
miniso|Miniso|MINISO|
funko|Funko|Funko|
netflix|Netflix|Netflix|
spotify|Spotify|Spotify|""",
    "home": """ikea|IKEA|IKEA|
ninja|Ninja|SharkNinja|sharkninja;ninja creami
stanley|Stanley 1913|Stanley (drinkware company)|stanley 1913;stanley tumbler
action|Action|Action (store)|action stores;magasins action
flying-tiger|Flying Tiger|Flying Tiger Copenhagen|flying tiger copenhagen
muji|Muji|Muji|
target|Target|Target Corporation|target corp;target stores
walmart|Walmart|Walmart|
airbnb|Airbnb|Airbnb|""",
    "apps": """tiktok|TikTok|TikTok|
klarna|Klarna|Klarna|
ebay|eBay|EBay|
etsy|Etsy|Etsy|
shopify|Shopify|Shopify|""",
}


def wiki_field(raw: str) -> dict[str, str]:
    if not raw:
        return {}
    if raw[2:3] == ":":
        return {raw[:2]: raw[3:], "fixed": "1"}
    return {"en": raw[1:], "fixed": "1"} if raw.startswith("=") else {"en": raw}


def slugify(s: str) -> str:
    import unicodedata

    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def seed() -> None:
    """Insert the watchlist. Curated text fields are refreshed; collected identifiers are kept."""
    with db.tx() as con:
        for sector, block in TRENDS.items():
            for line in block.strip().splitlines():
                tid, name, fr, wiki, aliases, image, facts, app_id = line.split("|")
                al = [a.strip().lower() for a in aliases.split(";") if a.strip()]
                con.execute(
                    """INSERT INTO trend(id,name,name_fr,sector,aliases,query,wiki,off_query,apps,image,origin,created_at)
                       VALUES(?,?,?,?,?,?,?,?,?,?, 'watchlist', ?)
                       ON CONFLICT(id) DO UPDATE SET name=excluded.name, name_fr=excluded.name_fr, sector=excluded.sector,
                         aliases=excluded.aliases, query=excluded.query, off_query=excluded.off_query, apps=excluded.apps,
                         image=excluded.image""",
                    (tid, name, fr, sector, json.dumps(al, ensure_ascii=False), al[0], json.dumps(wiki_field(wiki)),
                     facts, json.dumps([app_id] if app_id else []), image, db.now()),
                )  # fmt: skip
        for sector, block in BRANDS.items():
            for line in block.strip().splitlines():
                bid, name, wiki, aliases = line.split("|")
                al = sorted({name.lower(), *(a.strip().lower() for a in aliases.split(";") if a.strip())})
                # These names are everyday words: only their unambiguous aliases count as a mention.
                if bid in {
                    "coach",
                    "action",
                    "pandora",
                    "gap",
                    "mars",
                    "on-running",
                    "target",
                    "ninja",
                    "apple",
                    "celsius",
                    "whoop",
                    "meta",
                    "canon",
                    "puma",
                    "oura",
                }:
                    al = [a for a in al if a != name.lower()] + (
                        [name]
                        if bid in {"puma", "apple", "target", "meta", "canon", "celsius", "whoop", "oura"}
                        else []
                    )
                con.execute(
                    "INSERT INTO brand VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name, sector=excluded.sector, aliases=excluded.aliases",
                    (bid, name, sector, json.dumps(al, ensure_ascii=False), json.dumps(wiki_field(wiki))),
                )


def trends() -> list[dict]:
    out = db.rows("SELECT * FROM trend ORDER BY sector, id")
    for t in out:
        for k in ("aliases", "wiki", "apps"):
            t[k] = json.loads(t[k])
    return out


def brands() -> list[dict]:
    out = db.rows("SELECT * FROM brand ORDER BY sector, id")
    for b in out:
        for k in ("aliases", "wiki"):
            b[k] = json.loads(b[k])
    return out
