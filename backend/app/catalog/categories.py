"""The purchase categories: what Gen Z spends on, at the level a brand manager works at.

Format: id | sector | English | French | words that name it in a question or an article ; separated | Eurostat / BLS series | tracked subjects
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cache


@dataclass(frozen=True)
class Category:
    id: str
    sector: str
    en: str
    fr: str
    words: tuple[str, ...]
    stats: tuple[str, ...]
    trends: tuple[str, ...]

    @property
    def pattern(self) -> re.Pattern[str]:
        return _pattern(self.words)


@cache
def _pattern(words: tuple[str, ...]) -> re.Pattern[str]:
    alt = "|".join(re.escape(w).replace(r"\ ", r"[\s-]") for w in sorted(words, key=len, reverse=True))
    return re.compile(rf"(?<!\w)(?:{alt})(?:s|es|x)?(?!\w)", re.I)


_RAW = """
skincare|beauty|Skincare|Soins de la peau|skincare;skin care;soin;soins;soins de la peau;serum;sérum;moisturiser;moisturizer;hydratant;spf;acne;acné;routine beauté|I_BCBW;PERSCARE|k-beauty;snail-mucin;pdrn;niacinamide;azelaic-acid;bakuchiol;retinol;tallow-skincare;hypochlorous-acid;red-light-therapy;sunscreen;gua-sha;ceramides
makeup|beauty|Makeup|Maquillage|makeup;make-up;maquillage;lipstick;rouge à lèvres;foundation;fond de teint;mascara;blush;cosmetics;cosmétique|I_BCBW;PERSCARE|lip-oil;lip-stain;blush;mascara;foundation
fragrance|beauty|Fragrance|Parfum|fragrance;perfume;parfum;body mist;cologne;scent|I_BCBW;PERSCARE|body-mist;oud;perfume;solid-perfume
haircare|beauty|Haircare|Cheveux|haircare;hair care;hair product;shampoo;shampooing;cheveux;cheveu;hair oil;conditioner|I_BCBW;PERSCARE|hair-oiling;minoxidil;dry-shampoo;keratin
mens-grooming|beauty|Men's grooming|Soin homme|men's grooming;mens grooming;grooming;beard;barbe;men's skincare;men who wear makeup;men wear;hommes se;barber;barbier|I_BCBW;PERSCARE|looksmaxxing;beard-oil;mullet;safety-razor
nail-care|beauty|Nails|Ongles|nail;ongle;manicure;manucure;nail polish;vernis|I_BCBW;PERSCARE|press-on-nails;gel-nails;nail-polish
oral-care|beauty|Oral care|Dents et sourire|oral care;teeth;dent;toothpaste;dentifrice;whitening;blanchiment;toothbrush|PERSCARE|teeth-whitening;electric-toothbrush;tongue-scraper
clothing|fashion|Clothes & fast fashion|Vêtements et fast fashion|clothing;clothes;apparel;vêtement;fast fashion;outfit;tenue;jeans;wardrobe;garde-robe;mode;fashion|I_BCLOT1;APPAREL|jorts;capri-pants;polka-dots;y2k-fashion;quiet-luxury;gorpcore;baggy-jeans;bloomers;neck-scarves
secondhand|fashion|Second-hand fashion|Mode de seconde main|second-hand;secondhand;second hand;seconde main;resale;revente;thrift;friperie;pre-loved;pre-owned;occasion;consignment;vintage|I_BCLOT1;APPAREL|vintage-clothing;upcycled-fashion;vinted;depop;thrift-stores
sneakers|fashion|Sneakers|Sneakers|sneaker;trainers;baskets;kicks;running shoe;footwear|FOOTWEAR;I_BCLOT1|adidas-samba;barefoot-shoes;air-jordan;running-shoes
shoes|fashion|Shoes|Chaussures|shoe;chaussure;boots;bottes;ballerines;footwear;sabots|FOOTWEAR;I_BCLOT1|ballet-flats;tabi;mary-janes;clogs;cowboy-boots;loafers;kitten-heels
activewear|fashion|Activewear|Vêtements de sport|activewear;athleisure;sportswear;leggings;legging;gym clothes;tenue de sport;hoodie;football shirt|I_BCLOT1;I_BSPG;APPAREL|football-shirts;leggings;sports-bras;hoodies
jewelry|fashion|Jewelry & piercings|Bijoux et piercings|jewelry;jewellery;bijou;earring;boucle d'oreille;necklace;collier;engagement ring;diamond;diamant;bague;piercing;bracelet|I_BCLOT1;APPAREL|permanent-jewelry;charm-bracelets;lab-grown-diamonds;piercings;waist-chains
bags|fashion|Bags & accessories|Sacs et accessoires|handbag;sac à main;sac;tote bag;backpack;sac à dos;luxury;luxe;accessories;accessoire|I_BCLOT1;APPAREL|tote-bags;belt-bags;bag-charms
eyewear|fashion|Eyewear|Lunettes|eyewear;glasses;sunglasses;lunettes;contact lenses;lentilles|APPAREL|sunglasses;contact-lenses
energy-drinks|food|Energy drinks|Boissons énergisantes|energy drink;boisson énergisante;boissons énergisantes;caffeine;caféine;pre-workout|I_BFDS;FOODAWAY|energy-drinks;yerba-mate;pre-workout
plant-based|food|Plant-based|Végétal|plant-based;vegan;végan;vegetarian;végétarien;végétal;oat milk;meat alternative;tofu|I_BFDS;FOODHOME|oat-milk;tofu;meat-alternatives;tempeh
coffee-matcha|food|Coffee, matcha & boba|Café, matcha et bubble tea|coffee;café;matcha;bubble tea;boba;iced coffee;latte;thé;coffee shop|I_BFDR;FOODAWAY|matcha;hojicha;cold-brew;bubble-tea;iced-coffee
snacks|food|Snacks & protein|Snacks et protéines|snack;snacking;grignotage;protein;protéine;protéines;protein bar;healthy eating;healthy|I_BFDS;FOODHOME|protein-snacks;cottage-cheese;chia;fibre;tinned-fish;skyr;hot-honey
sweets|food|Viral sweets|Sucreries virales|candy;bonbon;chocolate;chocolat;dessert;sweets;ice cream;glace;pastry;pâtisserie|I_BFDS;FOODHOME|dubai-chocolate;ube;pistachio;mochi;swedish-candy;croissants;japanese-cheesecake
asian-food|food|Korean & Asian food|Cuisine coréenne et asiatique|korean food;k-food;cuisine coréenne;asian food;cuisine asiatique;noodles;nouilles;ramen;sushi;japanese cuisine;japanese food;filipino food;korean cuisine;asian restaurant;k-ramen|I_BFDR;FOODAWAY|kimchi;gochujang;buldak;tteokbokki;ramen;sushi;malatang
alcohol|food|Alcohol, low & no|Alcool et sans alcool|alcohol;alcool;drinking;beer;bière;wine;vin;cocktail;mocktail;sober;sobriety;sobriété;sans alcool;bar tab|ALCBEVG|non-alcoholic-beer;mocktails;spritz;sober-curious;hard-seltzer
food-delivery|food|Food delivery & eating out|Livraison et restaurants|food delivery;livraison;livraison de repas;takeaway;vente à emporter;fast food;fast-food;restaurant;dining out;takeout;eating out;hors domicile|I_BFDR;FOODAWAY|smash-burger;too-good-to-go;uber-eats;doordash;deliveroo
functional-drinks|food|Functional drinks|Boissons fonctionnelles|functional drink;functional wellness drink fonctionnelle;soda;electrolyte;gut health;kombucha;hydration;hydratation;beverage;boisson|I_BFDS;FOODHOME|kombucha;prebiotic-soda;electrolytes;sea-moss;kefir;coconut-water;dirty-soda;shirley-temple
smartphones|tech|Smartphones|Smartphones|smartphone;phone;téléphone;iphone;android;screen time;temps d'écran;refurbished;reconditionné|I_BEEQU1|dumbphones;iphone;foldable-phones;refurbished-phones;iphone-duo
audio|tech|Audio|Audio|headphone;casque audio;earbud;écouteur;wired headphones;speaker;enceinte;ipod|I_BEEQU1|open-earbuds;cd-players;noise-cancelling;ipod
gaming-hardware|tech|Consoles & gaming gear|Consoles et matériel gaming|console;gaming pc;nintendo;playstation;xbox;nintendo switch;keyboard;clavier;gaming device|I_BHARD1;I_BGAMES2|handheld-gaming;switch-2;mechanical-keyboards;steam-deck;ps5;nex-playground
wearables|tech|Wearables|Objets connectés portés|wearable;smartwatch;montre connectée;fitness tracker;smart ring;bague connectée;smart glasses;lunettes connectées|I_BEEQU1|smart-rings;smart-glasses;smartwatches
creator-gear|tech|Cameras & creator gear|Photo et matériel de créateur|camera;appareil photo;digital camera;point-and-shoot;film photography;content creation;creator;créateur;microphone|I_BEEQU1|compact-cameras;instant-cameras;film-photography;action-cameras
smart-home|tech|Smart home|Maison connectée|smart home;maison connectée;smart speaker;led light;robot vacuum;aspirateur robot;home automation|I_BEEQU1|led-lighting;robot-vacuums;smart-speakers
ai-tools|tech|AI tools|Outils d'IA|ai;ia;artificial intelligence;intelligence artificielle;chatbot;chatgpt;generative ai;ia générative||ai-companions;chatgpt;vibe-coding;claude-ai;gemini-ai
music|play|Music & vinyl|Musique et vinyles|music;musique;spotify;vinyl;vinyle;streaming music;album;playlist|I_BMUSS2;ENTRTAIN|vinyl-records;spotify;apple-music;cassettes;bad-bunny;jul;theodora;katseye
video-streaming|play|Film, series & anime|Films, séries et animés|netflix;streaming;series;série;film;movie;cinema;cinéma;anime;animé;tv;k-drama|I_BFLMS2;ENTRTAIN|film-clubs;anime;k-dramas;micro-dramas;heated-rivalry;the-odyssey;kpop-demon-hunters
video-games|play|Video games|Jeux vidéo|video game;gaming;gamer;jeu vidéo;jeux vidéo;in-game;roblox;fortnite;mobile game|I_BGAMES2;ENTRTAIN|roblox;fortnite;gacha-games;minecraft;gta-6;zelda-oot;cod-mw4;ea-fc-27;pokopia;arc-raiders;brawl-stars
live-events|play|Concerts & nightlife|Concerts et sorties|concert;festival;live music;nightlife;soirée;sortie;sorties;club;party;fête;ticket;billet|I_BTICK2;ENTRTAIN|concerts;music-festivals;karaoke;sober-raves
books|play|Books & BookTok|Livres et BookTok|books;livre;booktok;readers;reading habits;lecture;novel;roman;manga;e-book;library|I_BBOOKNLG;ENTRTAIN|booktok;romantasy;e-readers;manga;audiobooks;fourth-wing;acotar
collectibles|play|Collectibles & plush|Objets de collection et peluches|collectible;collectable;blind box;mystery box;trading card;plush;peluche;toy;jouet;figurine;labubu;kidult;kidulting|ENTRTAIN|labubu;blind-boxes;sonny-angel;jellycat;squishmallows;pokemon-cards;one-piece-cards;needoh;disney-lorcana
hobbies|play|Crafts & slow hobbies|Loisirs créatifs|hobby;hobbies;loisir créatif;craft;crochet;knitting;tricot;colouring;coloring;coloriage;journaling;puzzle;board game;jeu de société;building kit|ENTRTAIN|crochet;mahjong;colouring-books;junk-journaling;lego-adults;3d-printing;pottery;knitting;needlepoint;birdwatching
travel|play|Travel|Voyage|travel;voyage;trips;holiday;vacation;vacances;hostel;auberge;airbnb;flights;tourism;traveller;traveler|ENTRTAIN|night-trains;van-life;hostels;interrail;solo-travel
gym|wellness|Gym & fitness|Salle de sport et fitness|gym;fitness;workout;salle de sport;musculation;pilates;membership;strength training;exercise;hyrox|I_BSPG;ENTRTAIN|pilates;hyrox;weighted-vest;calisthenics;strength-training
sports|wellness|Sports & outdoor|Sports et plein air|sport;sporting;padel;pickleball;tennis;running;run club;course à pied;marathon;hiking;randonnée;climbing;escalade|I_BSPG;ENTRTAIN|padel;pickleball;run-clubs;bouldering;hiking;interval-walking
supplements|wellness|Supplements|Compléments alimentaires|supplement;complément alimentaire;compléments;vitamin;vitamine;creatine;créatine;collagen;gummies;whey|I_BMED1|creatine;ashwagandha;lions-mane;collagen;whey;berberine
mental-wellness|wellness|Mental wellness|Bien-être mental|mental health;santé mentale;wellness;bien-être;therapy;thérapie;meditation;méditation;stress;anxiety;anxiété;self-care;digital detox|I_BHLFTS2|breathwork;digital-detox;mindfulness;diary-journaling
recovery|wellness|Recovery & spa|Récupération et spa|recovery;récupération;sauna;cold plunge;bain froid;spa;massage;social wellness||cold-plunge;sauna;massage-guns
sleep|wellness|Sleep|Sommeil|sleep;sommeil;melatonin;mélatonine;magnesium;insomnia;sleep tracker;sleep aid;sleepmaxxing||magnesium;mouth-taping;weighted-blankets;melatonin
period-care|wellness|Period care|Protections menstruelles|period care;period underwear;menstrual;menstruel;menstruelle;tampon;règles;culotte menstruelle|PERSCARE|menstrual-cups;period-underwear;tampons
home-decor|home|Room decor|Déco de chambre|decor;déco;décoration;room decor;interior design;aesthetic room;poster;home furnishing|I_BFURN1;HHFURNSH|mid-century;lava-lamps;dopamine-decor
plants|home|Houseplants|Plantes d'intérieur|houseplant;plante;plant parent;indoor plant;plante d'intérieur;gardening;flowers;fleurs|HHFURNSH|houseplants;monstera;pothos
candles|home|Candles & home scent|Bougies et senteurs|candle;bougie;home fragrance;diffuser;diffuseur;incense;encens;parfum d'intérieur|HHFURNSH|scented-candles;incense;aroma-diffusers
kitchen|home|Kitchen gadgets|Petit électroménager|air fryer;friteuse;blender;espresso;coffee machine;machine à café;kitchen appliance;kitchenware;cuisine équipée;appliance;électroménager;tumbler;gourde;cookware|HHFURNSH|air-fryer;home-espresso;reusable-tumblers;ice-cream-makers;rice-cookers
furniture|home|Furniture|Meubles|furniture;meuble;sofa;canapé;desk;first home|I_BFURN1;HHFURNSH|sofas;standing-desks;bean-bags
electric-cars|mobility|Electric cars|Voitures électriques|electric car;electric vehicle;evs;voiture électrique;tesla;byd|TRANS|electric-cars;byd;tesla;renault-5
used-cars|mobility|First & used cars|Première voiture et occasion|used car;first car;cars;car buying;car shoppers;vehicle;voiture;voiture d'occasion;automobile;driving licence;permis|TRANS|used-cars;hybrid-cars;classic-cars
ride-hailing|mobility|Rides & carpooling|VTC et covoiturage|ride-hailing;uber ride;ride-hailing app;taxi;vtc;rideshare;covoiturage;carpool;robotaxi|TRANS|uber;bolt;blablacar;robotaxis
micromobility|mobility|Bikes & scooters|Vélos et trottinettes|e-bike;bike;vélo;vélo électrique;scooter;trottinette;bike sharing;micromobility|TRANS|e-bikes;e-scooters;bike-sharing
shopping-apps|apps|Shopping apps & social commerce|Applis d'achat et social shopping|tiktok shop;social commerce;social shopping;live shopping;live-shopping;online shopping;achat en ligne;achats en ligne;marketplace;shein;temu;amazon;e-commerce;impulse;haul|I_BCLOT1|whatnot;tiktok-shop;temu;shein;yuka
social-apps|apps|Social apps|Applis sociales|social media;réseau social;réseaux sociaux;tiktok;instagram;snapchat;youtube;reddit;pinterest;influencer;influenceur;bereal||strava;partiful;locket;substack;bereal;threads;capcut
bnpl|apps|Buy now, pay later|Paiement fractionné|buy now pay later;buy now, pay later;bnpl;klarna;affirm;pay in 3;paiement fractionné;paiement en plusieurs fois;instalment;installment;credit card|TOTALEXP|bnpl;klarna-app;afterpay
investing|apps|Money & investing|Argent et investissement|investing;investir;investissement;épargne;saving;savings;budget;crypto;bitcoin;stocks;stock market;etf;trading;finances|TOTALEXP|revolut;etf;bitcoin;trade-republic;robinhood;prediction-markets
pet-care|home|Pets|Animaux|pet;pet food;pet care;dog;chien;cat;chat;animal de compagnie;animaux|HHFURNSH|pet-food;pet-insurance;pet-strollers
online-learning|apps|Online learning|Apprendre en ligne|online course;learners;learn a language;learning a new language;e-learning;apprentissage;duolingo;cours en ligne;formation;language learning;langue;tutoring|TOTALEXP|duolingo;online-courses;anki
"""


def _parse() -> dict[str, Category]:
    out = {}
    for line in _RAW.strip().splitlines():
        cid, sector, en, fr, words, stats, trends = line.split("|")
        split = lambda s: tuple(x.strip() for x in s.split(";") if x.strip())  # noqa: E731
        out[cid] = Category(cid, sector, en, fr, split(words), split(stats), split(trends))
    return out


CATEGORIES = _parse()
OF_TREND = {t: c.id for c in CATEGORIES.values() for t in c.trends}


def find(text: str, limit: int = 3) -> list[str]:
    """Categories named in a question, the most specific words first."""
    hits = []
    for c in CATEGORIES.values():
        ms = c.pattern.findall(text)
        if ms:
            hits.append((max(len(m) for m in ms), len(ms), c.id))
    return [h[2] for h in sorted(hits, reverse=True)[:limit]]
