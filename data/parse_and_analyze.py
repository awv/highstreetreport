#!/usr/bin/env python3
"""
Comprehensive parser, trade classifier, and dual-metric analyzer for
Newport High Street (1740–2026) Master Dataset.
"""

import csv
import json
import re
import collections
from pathlib import Path

BASE_DIR = Path("/Users/robgale/.gemini/antigravity/scratch/newport-high-street-cornucopia")
CSV_PATH = BASE_DIR / "data" / "master_list.csv"
OUT_RECORDS_CSV = BASE_DIR / "data" / "classified_plot_years.csv"
OUT_SUMMARY_JSON = BASE_DIR / "data" / "summary_stats.json"

SECTORS = [
    "Apparel, Drapery & Footwear",
    "Food, Grocery & Provisions",
    "Pubs, Inns, Hotels & Nightlife",
    "Cafes, Dining & Fast Food",
    "Home, Hardware & Craft Makers",
    "Specialist Retail, Print & Luxury",
    "Health, Optical & Personal Care",
    "Finance, Legal & Professional",
    "Civic, Postal, Media & Utilities",
    "Charity, Discount & Betting",
]

# Known permanent physical clearances (plot -> (year_demolished, clearance_event))
DEMOLISHED_PLOTS = {
    "No. 1": (1896, "1890s Bridge Approach Widening"),
    "No. 2": (1893, "1890s Bridge Approach Widening"),
    "No. 71": (1936, "1935 Shaftesbury Street Clearance"),
    "No. 72": (1936, "1935 Shaftesbury Street Clearance"),
    "No. 73": (1936, "1935 Shaftesbury Street Clearance"),
    "No. 74": (1936, "1935 Shaftesbury Street Clearance"),
    "No. 75": (1936, "1935 Shaftesbury Street Clearance"),
    "No. 76": (1936, "1935 Shaftesbury Street Clearance"),
    "No. 77": (1936, "1935 Shaftesbury Street Clearance"),
    "No. 58": (1947, "1940s Savoy / GPO Rebuilding"),
    "No. 58a": (1947, "1940s Savoy / GPO Rebuilding"),
    "No. 59": (1947, "1940s Savoy / GPO Rebuilding"),
    "No. 3": (1972, "1972 Old Green Interchange Clearance"),
    "No. 4": (1972, "1972 Old Green Interchange Clearance"),
    "No. 4a": (1972, "1972 Old Green Interchange Clearance"),
    "No. 5": (1972, "1972 Old Green Interchange Clearance"),
    "No. 6": (1972, "1972 Old Green Interchange Clearance"),
    "No. 7": (1972, "1972 Old Green Interchange Clearance"),
    "Prince's Chambers": (1974, "1972 Old Green / Station Approach Clearance"),
    "No. 63": (1973, "1972 Old Green Interchange Clearance"),
    "No. 64": (1973, "1972 Old Green Interchange Clearance"),
    "No. 65": (1973, "1972 Old Green Interchange Clearance"),
    "No. 66": (1973, "1972 Old Green Interchange Clearance"),
    "No. 67": (1973, "1972 Old Green Interchange Clearance"),
    "No. 68": (1973, "1972 Old Green Interchange Clearance"),
    "No. 69": (1973, "1972 Old Green Interchange Clearance"),
    "No. 70": (1973, "1972 Old Green Interchange Clearance"),
    "No. 78": (1973, "1972 Old Green Interchange Clearance"),
    "No. 79": (1973, "1972 Old Green Interchange Clearance"),
    "No. 80": (1973, "1972 Old Green Interchange Clearance"),
    "No. 81": (1973, "1972 Old Green Interchange Clearance"),
    "No. 82": (1973, "1972 Old Green Interchange Clearance"),
    "No. 83": (1973, "1972 Old Green Interchange Clearance"),
    "No. 84": (1973, "1972 Old Green Interchange Clearance"),
}

# Landmarks / intersecting streets after specific addresses
LANDMARKS_AFTER = {
    "No. 2": "Old Green",
    "No. 7-8": "Carpenter's Arms Lane",
    "No. 11c": "Market Arcade",
    "No. 21": "Market Street",
    "No. 23b": "Market Entrance",
    "No. 25": "Crown Arcade",
    "No. 26a": "Griffin Street",
    "No. 33": "End of East Side (Westgate)",
    "No. 44": "Newport Arcade",
    "Prince's Chambers": "Station Approach",
    "No. 62": "Thomas Street",
    "No. 69": "Castle Precincts",
    "No. 70a": "Shaftesbury Street",
    "No. 77": "Castle & Bridge Approach",
}

CLASSIFICATION_RULES = [
    # 10. Charity, Discount & Betting
    (r"\b(charity shops?|bargain shops?|hospice|tenovus|ty hafan|barnado'?s?|epilepsy|league of pity|cancer research|help the aged|white elephant|secondhand shops?|multi international aid|relate|poppy depot|poppies|flag day shop)\b",
     "Charity, Discount & Betting", "Charity & Secondhand Shop"),
    (r"\b(betfred|william hill|betting|bookmakers?|tote offices?|turf\.\s*com)\b",
     "Charity, Discount & Betting", "Betting & Bookmaker"),
    (r"\b(amusements?|stardust|billiard hall|pool hall)\b",
     "Charity, Discount & Betting", "Amusements & Billiards"),
    (r"\b(poundworld|pricerite|what!\s*variety|bob shop|1d bazaar|marks and spencer|variety shops?|discount household|everything a shilling|discount shop)\b",
     "Charity, Discount & Betting", "Discount & Variety Bazaar"),

    # 8. Finance, Legal & Professional
    (r"\b(banks?|banking|natwest|national provincial|national westminster|lloyds bank|barclays|martins bank|midland bank|abbey national|building societ(?:y|ies)|principality|halifax|cheltenham and gloucester|provincial building|credit association|money society|loans?|financiers?|mortgages?|bullion|war saving)\b",
     "Finance, Legal & Professional", "Bank & Building Society"),
    (r"\b(solicitors?|solictors?|attorneys?|leo abse|davis,?\s*lloyd|davis and justice|davis and lloyd|emmanuel,?\s*marks|lyne and co)\b",
     "Finance, Legal & Professional", "Solicitor & Legal"),
    (r"\b(accountants?|auditors?|assurance|insurance|pearl assurance|wesleyan|friendly society|benefit trust|stock and share)\b",
     "Finance, Legal & Professional", "Accountant & Insurance"),
    (r"\b(architects?|surveyors?|civil engineers?|mining & civil|chief engineer|engineer|thraves|fawckner)\b",
     "Finance, Legal & Professional", "Architect, Surveyor & Engineer"),
    (r"\b(auctioneers?|auction rooms?|auction mart|sale rooms?|valuers?|estate agents?|estate offices?|tredegar estate|tredegar wharf|house & estate|house agents?|property centre|property services|property & investment|property owners|housing association|seren group|crown & co)\b",
     "Finance, Legal & Professional", "Auctioneer & Estate Agent"),
    (r"\b(employment agenc(?:y|ies)|manpower|staff uk|careers wales|youth emplyment|mbs bureau|accountancy personnel|meridian business)\b",
     "Finance, Legal & Professional", "Employment & Recruitment Agency"),
    (r"\b(colliery proprietors?|coal & coke|coal merchants?|coal co|blaendare|hardwick colliery|navigation coal|scrap metal|scrap merchants?|commission agents?|advertising & emigration|typewriting|duplicating|duplication|security|star brick|contracting|chambers)\b",
     "Finance, Legal & Professional", "Commercial, Coal & Business Office"),

    # 9. Civic, Postal, Media & Utilities
    (r"\b(post office|postmaster|gpo)\b",
     "Civic, Postal, Media & Utilities", "Post Office"),
    (r"\b(south wales argus|western mail|evening post|south wales echo|weekly mail|bbc cymru|publishers?)\b",
     "Civic, Postal, Media & Utilities", "Newspaper & Broadcast Media"),
    (r"\b(electricity|rediffusion|bus service|railway company|railway station|parcels office|turnpike trust|taxicab|taxi-cab)\b",
     "Civic, Postal, Media & Utilities", "Utilities & Transport Office"),
    (r"\b(council offices?|board of health|social services|inspector of taxes|inspector of factories|inland revenue|valuation office|government building|recruitment office|recruiting offices|rifle battallion|raf\b|conservative|labour party|plaid cymru|committee room|citizens' advice|citizens guild|volunteer force|y\.v\.f\.|masonic hall|county club|athletic club|bridge academy|spiritualist|christian science|promoting christian|order of the cross|usda[w]?|training school|pagefield college|foreign language school|ladies school|school of motoring|music foundation|new pathways|electric theatre|rialto cinema)\b",
     "Civic, Postal, Media & Utilities", "Civic, Club, Education & Cinema"),

    # 3. Pubs, Inns, Hotels & Nightlife (including live music venues like Le Pub & The Corn Exchange)
    (r"\b(public houses?|pubs?\b|inns?\b|hotels?|beer houses?|beer retailers?|taverns?|bunch of grapes|old ship|carpenters'? arms|carpenters\s+public|king's head|heathcock|heath cock|tredegar arms|greyhound|three horse shoes|mitre|coach and horses|red cow|murenger house|yates's|le pub|le public|tiny rebel|urban tap|hogarths|chartist arms|frog & bucket|dooley's|old monk|front page|the page|simpsons|louisville|harley bar|brownsugar|chicago rock|crazy diamond|legacy lounge|madame jojo'?s?|nightclubs?|bar/club|fun bar|sports bar|retro bar|cocktail bar|karaoke|game bar|music venue|corn exchange|la bamba|el siecos|cocos|tan's bar|sipping tinnies|chapter\s+bar|delilah's|infusion|lineker's|mojo|yolo|edwards|bar np20|arabesque|glitter ball|harvey'?s of newport|morgans|cozy joe'?s?|hanigans)\b",
     "Pubs, Inns, Hotels & Nightlife", "Pub, Inn, Hotel, Bar & Venue"),
    (r"\b(wine and spirit|wines and spirits|wine merchants?|spirit merchants?|spirit dealers?|spirit vaults|wine vaults|brewers|lloyd & yorath|lloyd and yorath|john dobell|arthur cooper|direct wine|vineyard|wine bar)\b",
     "Pubs, Inns, Hotels & Nightlife", "Wine & Spirit Merchant"),

    # 4. Cafes, Dining & Fast Food
    (r"\b(fast food|mcdonald's|wimpy|great british burger|subway|sandwich bar|fried chicken|take away|red onion|milk bar|fortsnacks)\b",
     "Cafes, Dining & Fast Food", "Fast Food, Milk Bar & Takeaway"),
    (r"\b(eating houses?|dining rooms?|chop houses?|coffee taverns?|coffee rooms?|coffee houses?|coffee shops?|coffee and cards|coffee bar|ichthus|tea rooms?|tea houses?|cafes?|restaurants?|silver grill|scarletts|tandoori|moti raj|indian restaurants?|popadoms|mughal empire|bbq|low and slow|dirty south|caribbean|portuguese|por-do-sol|steak|chablis|falafilo|wy da|fagins|rumours|reflex|slipping jimmy'?s?|dixie's|eternaty|shout|chutney charlies|parc central|sixteen|the mikado)\b",
     "Cafes, Dining & Fast Food", "Cafe, Dining Room & Restaurant"),

    # 7. Health, Optical & Personal Care (check Hairdresser/Optician/Chemist before Cutlers/Jewellers)
    (r"\b(hairdressers?|hairdressing|hair dresser|haircutting|hair cutting|hair specialists?|hair stylists?|hair treatments?|hair & scalp|hair fashion|hair salons?|hair studios?|haridressing|culture parlours?|perfumers?|barbers?|toni & guy|beauty|nails|salons?|pompadour|celly's)\b",
     "Health, Optical & Personal Care", "Hairdresser, Barber & Beauty"),
    (r"\b(opticians?|eyesight|specsavers|optic shop|esdaile|cutlers and opticians)\b",
     "Health, Optical & Personal Care", "Optician"),
    (r"\b(chemists?|druggists?|pharmac(?:y|ies)|medical hall|apothecar(?:y|ies)|bannister & thatcher|clarke's|toiletries|cosmetics|concord discount)\b",
     "Health, Optical & Personal Care", "Chemist, Pharmacy & Toiletries"),
    (r"\b(dentists?|dental|dentorium|teeth adapters|surgeons?|m\.d\.|f\.r\.c\.s|chiropodists?|osteopaths?|nutritional|surgical appliance)\b",
     "Health, Optical & Personal Care", "Doctor, Dentist & Clinic"),

    # 1. Apparel, Drapery & Footwear
    (r"\b(boots?|shoes?|shoemakers?|bootmakers?|footwear|stead & simpson|trueform|w\.\s*evans|george oliver|ravel|easiephit|cobblers?|footnotes)\b",
     "Apparel, Drapery & Footwear", "Boot & Shoemaker / Footwear"),
    (r"\b(tailors?|tailoring|clothiers?|clothing|outfitters?|menswear|men's wear|men's clothing|montague burton|fifty shilling|two-ten|john collier|masters and co|weaver to wearer|alexandre|hodges|john temple|ciro citterio|gentleman's outfitter|gents outfitter|hosiers?|hosiery|mercers?|shirts?|ties?|kimptons|henry cordy|burcham|donegal)\b",
     "Apparel, Drapery & Footwear", "Tailor, Clothier & Menswear"),
    (r"\b(drapers?|drapery|milliners?|millinery|costumiers?|mantles?|gowns?|fashion|ladies' fashion|ladieswear|ladies' outfitters?|ladies and children|ladies accessories|bibi bags|bridal|bonnets?|hatters?|hats and caps|hats and coats|hat and cap|hat manufacturers?|fur co|furriers?|underclothing|baby linen|children's item|tiny tots|corsets?|trimming shop|schoolwear|jeans centre|boutiques?|raincoats?|stone-dri|slendos|c & a|richard shops|willsons|style & mantle|fanbury'?s?|noel fashions|whitfields|redshaw|baker and manhire|henry dew|dressmakers?|dressmaking|alterations?|hawkshead|french connection)\b",
     "Apparel, Drapery & Footwear", "Draper, Milliner & Fashion"),
    (r"\b(dyers and cleaners|cleaners|cleaning|bollom|johnson cleaners|johnsons)\b",
     "Apparel, Drapery & Footwear", "Dry Cleaner & Dyer"),

    # 2. Food, Grocery & Provisions
    (r"\b(butchers?|pork butchers?|purveyors?|eastman's|frozen mutton|mutton co|dewhurst|peglers?)\b",
     "Food, Grocery & Provisions", "Butcher & Meat Purveyor"),
    (r"\b(fishmongers?|mac fisheries|game, fish)\b",
     "Food, Grocery & Provisions", "Fishmonger & Poulterer"),
    (r"\b(bakers?|greggs|pastrycooks?|confectioners?|confecttioners?|confectionery|confectionists?|sweet shop|meesons|lovell'?s?|butter creams|cake decorating|food hints|wauters|fort'?s|forte's)\b",
     "Food, Grocery & Provisions", "Baker & Confectioner"),
    (r"\b(grocers?|grocery|tea warehouse|tea dealers?|tea merchants?|tea co|tea stores|\btea\b|provisions?|supply stores|cordey'?s?|tallow chandlers?|dair(?:y|ies)|maypole|pie shop|fruiterers?|fruit and veg|african foods|food shop|general stores?|general merchants?|people's provider|watkins provider|household supply|italian warehouseman)\b",
     "Food, Grocery & Provisions", "Grocer, Tea & Provisions"),

    # 5. Home, Hardware & Craft Makers
    (r"\b(saddlers?|saddle and harness|curriers?|tanners?|tannery|coachbuilders?|leather & rubber|leather factors|leather goods|india rubber|gutta percha|umbrellas?|briar pipe)\b",
     "Home, Hardware & Craft Makers", "Saddler, Currier & Leather/Coach"),
    (r"\b(ironmongers?|blacksmiths?|guns and ammunition|guns\b|tools?|cutlers?|cutlery|agricultural|colliery furnishers|seed shop|seedsman|corn and seed|corn, seed|horticulturists?|fertilizers?|cement|corrugated sheeting|contractors?|builders?|builders' supplies|carpenters?|boat builders?|timber merchants?|anglian windows|electrical|decorating supplies|deco-mart|wool stapler|signs & display|rubber & waste)\b",
     "Home, Hardware & Craft Makers", "Ironmonger, Hardware, Trade & Seed"),
    (r"\b(cabinet makers?|cabinet manufactory|house furnishers?|house furniture|furnishers?|furnishings?|furniture|bedding|curtains?|haberdashery|china|earthenware|sculptures|carver and gilder|picture dealers?|antiques?|interior decorations|sewing machines?|singer|household goods)\b",
     "Home, Hardware & Craft Makers", "Furniture, China, Antiques & Sewing"),

    # 6. Specialist Retail, Print & Luxury
    (r"\b(jewellers?|jewllers?|jewellery|watchmakers?|watch & clock|watches of switzerland|goldsmiths?|silversmiths?|h\.?\s*samuel|ratners|crystals|xclusive)\b",
     "Specialist Retail, Print & Luxury", "Jeweller & Watchmaker"),
    (r"\b(booksellers?|stationers?|stationery|newsagents?|newspapers|printers?|printing|engravers?|engraving|librar(?:y|ies)|bookstall|w\.h\.\s*smith|greenland|noah's ark|joyce|card shop|cardshops|cards|art supplies|fine art|general dealer)\b",
     "Specialist Retail, Print & Luxury", "Bookseller, Stationer, News & Cards"),
    (r"\b(tobacconists?|tobaconnists?|tobacco|supercigs|supernews|smokers service|bewlay)\b",
     "Specialist Retail, Print & Luxury", "Tobacconist"),
    (r"\b(musical instruments?|pianos?|pianofortes?|music warehouse|music teacher|radios?|wireless|televisions?|tvs|gramophones?|records|audio|electronics|tandy|gamlins|boyds of bond street|godfrey & co|max stone|spillers|ingertone)\b",
     "Specialist Retail, Print & Luxury", "Music, Radio, TV & Electronics"),
    (r"\b(photographers?|portraits?|studios?|film developers|supasnaps|artists and photographers)\b",
     "Specialist Retail, Print & Luxury", "Photographer & Studio"),
    (r"\b(fancy goods|fancy dealers?|fancy repositor(?:y|ies)|berlin wool|toys?|toyman|bazaar|gifts?|gift centre|gift shop|welsh gifts|spinning wheel|handbags|leather dealers|salisburys|salisbury's|travel goods|sports|sporting goods|sports depot|fussells|board games|underhive|florists?|floral|fish tanks|tropical pool|motorcycles?|scooters?|army stores|travel agents?|travel agenc(?:y|ies)|treavel|eurotours|shamrock|baskets exhibition|carnival depot|art raffle|decorative work)\b",
     "Specialist Retail, Print & Luxury", "Toys, Gifts, Sports, Travel & Specialist"),
    (r"\b(department stores?|british home stores|universal stores|hills and steele|hills & steele|jon wills)\b",
     "Specialist Retail, Print & Luxury", "Department Store"),
]

COMPILED_RULES = [(re.compile(pat, re.I), sec, sub) for pat, sec, sub in CLASSIFICATION_RULES]

KNOWN_NAME_OVERRIDES = {
    "napper?": ("Food, Grocery & Provisions", "Grocer, Tea & Provisions"),
    "peter napper?": ("Food, Grocery & Provisions", "Grocer, Tea & Provisions"),
    "john frost?": ("Apparel, Drapery & Footwear", "Draper, Milliner & Fashion"),
    "daniel baker?": ("Apparel, Drapery & Footwear", "Tailor, Clothier & Menswear"),
    "rebecca harrhy?": ("Pubs, Inns, Hotels & Nightlife", "Wine & Spirit Merchant"),
    "barabas brough?": ("Pubs, Inns, Hotels & Nightlife", "Wine & Spirit Merchant"),
    "webber?": ("Specialist Retail, Print & Luxury", "Jeweller & Watchmaker"),
    "evan morgan?": ("Apparel, Drapery & Footwear", "Tailor, Clothier & Menswear"),
    "edwin newman": ("Home, Hardware & Craft Makers", "Furniture, China, Antiques & Sewing"),
    "edwin newman\nmr blew?": ("Home, Hardware & Craft Makers", "Furniture, China, Antiques & Sewing"),
    "personal house of edwin newman of moss & newman (53)": ("Market/Residential", "Private Residence"),
    "mr blew?": ("Health, Optical & Personal Care", "Chemist, Pharmacy & Toiletries"),
    "cloth hall": ("Apparel, Drapery & Footwear", "Tailor, Clothier & Menswear"),
    "w.h. parsons?": ("Home, Hardware & Craft Makers", "Saddler, Currier & Leather/Coach"),
    "h.w. ?": ("Unknown", "Unknown"),
    "mr wells\n(nugent wells?)": ("Specialist Retail, Print & Luxury", "Jeweller & Watchmaker"),
    "may have been created when the new bank was built.": ("Rebuilding", "Rebuilding / Alteration"),
    "alfred williams": ("Health, Optical & Personal Care", "Chemist, Pharmacy & Toiletries"),
    "mr roberts": ("Food, Grocery & Provisions", "Grocer, Tea & Provisions"),
    "miss s jones": ("Food, Grocery & Provisions", "Baker & Confectioner"),
    "little & sons?": ("Apparel, Drapery & Footwear", "Tailor, Clothier & Menswear"),
    "arnold": ("Home, Hardware & Craft Makers", "Ironmonger, Hardware, Trade & Seed"),
    "leslie jacobs & co.?": ("Specialist Retail, Print & Luxury", "Tobacconist"),
    "dutfield & frost": ("Home, Hardware & Craft Makers", "Ironmonger, Hardware, Trade & Seed"),
    "the red house\nsamuel etheridge": ("Pubs, Inns, Hotels & Nightlife", "Pub, Inn, Hotel, Bar & Venue"),
    "pointer dog for sale, owner unknown": ("Unknown", "Unknown"),
    "livestock auction": ("Finance, Legal & Professional", "Auctioneer & Estate Agent"),
    "advert for canvassers for eastern and western valley railway": ("Civic, Postal, Media & Utilities", "Utilities & Transport Office"),
    "advert mentions upper floors and cellars being connected to 37": ("Rebuilding", "Rebuilding / Alteration"),
    "office": ("Finance, Legal & Professional", "Commercial, Coal & Business Office"),
    "the courtyard": ("Pubs, Inns, Hotels & Nightlife", "Pub, Inn, Hotel, Bar & Venue"),
    "ent?": ("Unknown", "Unknown"),
    "....barker?": ("Unknown", "Unknown"),
    "murenger house — for sale": ("Vacant", "Vacant / To Let"),
    "citaco limited?": ("Apparel, Drapery & Footwear", "Tailor, Clothier & Menswear"),
    "t.a. grove": ("Apparel, Drapery & Footwear", "Tailor, Clothier & Menswear"),
    "delamark ingleton?": ("Food, Grocery & Provisions", "Grocer, Tea & Provisions"),
    "samuel polak? james wintle?": ("Apparel, Drapery & Footwear", "Tailor, Clothier & Menswear"),
    "mrs elizabeth cobb": ("Market/Residential", "Private Residence"),
    "mrs hopkins (selling off jewellery business)": ("Specialist Retail, Print & Luxury", "Jeweller & Watchmaker"),
    "john price & co. (newport house)\nauction of stock": ("Apparel, Drapery & Footwear", "Tailor, Clothier & Menswear"),
    "post office (disused)": ("Vacant", "Vacant / To Let"),
}

def check_non_trading_status(raw_text):
    t = raw_text.strip().replace("\xa0", " ")
    tl = t.lower()
    if not t:
        return ("Blank", "Blank")
    if t.upper() in ("UNKNOWN", "?", "BLANK", "BLANK?", "ADVERT", "NO NUMBER IN DIRECTORY", "BLANK (ACCORDING TO SD)"):
        return ("Unknown", "Unknown")
    if re.search(r"^(demolition|demolishing\??|shaftesbury street|bridge hotel\s*[—-]\s*gone\??|advertised for demolition)$", tl):
        return ("Demolished", "Demolished / Cleared")
    if "part of market" in tl:
        return ("Market/Residential", "Absorbed into Newport Market")
    if "king's court" in tl and "apartments" in tl:
        return ("Market/Residential", "Residential Apartments")
    if re.match(r"^(bec[ao]me no\.\s*\d+|widening of street\??)$", tl):
        return ("Rebuilding", "Street Realignment / Renumbering")
    if re.match(r"^(re-?building\??|construction of arcade\??|under alteration|shop refurbished|refurbishment|redevelopment|building modification application|tender advertised.*)$", tl):
        return ("Rebuilding", "Rebuilding / Alteration")
    if "rebuilding for gpo" in tl:
        return ("Rebuilding", "Rebuilding / Alteration")
    if re.match(r"^(planning (permission )?application.*|planing application.*|license application.*|change of use.*|temporary auction sale.*)$", tl, re.S):
        return ("Vacant", "Vacant / Planning Application")
    if re.match(r"^(vacant\??|void\??|empty\??|to let.*|for sale.*|shop void|still vacant\??|vacant \(.*\)|vacant (public house|hotel|restaurant)\??|post office \(disused\)|vacant\nlicense application.*)$", tl, re.S):
        return ("Vacant", "Vacant / To Let")
    if (tl.startswith("auction") or "paintings auction" in tl) and not any(k in tl for k in ["cornelius evans & son\nauctioneers", "auction rooms"]):
        return ("Vacant", "Stock / Furniture Auction")
    if tl.startswith("sale of stock") or "wareham's stock for sale" in tl or "fire salvage sale" in tl or "clearance sale" in tl or "large amount of shoes" in tl:
        return ("Vacant", "Closing / Salvage Sale")
    return None

def classify_chunk(text):
    t_clean = text.strip().replace("\xa0", " ")
    t_norm = re.sub(r"\s+", " ", t_clean.lower())
    t_ml = t_clean.lower()
    if t_ml in KNOWN_NAME_OVERRIDES:
        return KNOWN_NAME_OVERRIDES[t_ml]
    if t_norm in KNOWN_NAME_OVERRIDES:
        return KNOWN_NAME_OVERRIDES[t_norm]

    st = check_non_trading_status(t_clean)
    if st:
        return st

    for regex, sec, sub in COMPILED_RULES:
        if regex.search(t_clean):
            return (sec, sub)

    return ("UNCLASSIFIED", t_clean.replace("\n", " | "))

# Canonicalization of business names for Distinct Business & Longevity analysis
CANONICAL_PATTERNS = [
    (r"\bking'?s head\b", "King's Head Inn / Hotel"),
    (r"\bcarpenters'? arms\b|^carpenters\b", "Carpenters Arms"),
    (r"\bgreyhound\b", "The Greyhound"),
    (r"\bheath\s*cock\b", "Heathcock Inn"),
    (r"\bold green (inn|hotel)\b", "Old Green Inn / Hotel"),
    (r"\bbunch of grapes\b", "Bunch of Grapes"),
    (r"\bold ship\b", "Old Ship Inn"),
    (r"\btredegar arms\b", "Tredegar Arms Hotel"),
    (r"\bye olde? murenger house\b|^murenger house\b", "Ye Olde Murenger House (Pub & Restaurant)"),
    (r"\bjoseph\s*\.?f\.?\s*ewins\b|\bjames ewins\b", "Ewins (Confectioner)"),
    (r"\bthree horse shoes\b", "Three Horse Shoes"),
    (r"\bnational provincial\b|\bnational westminster\b|\bnatwest\b|\bprovincial banking corporation\b", "NatWest / National Provincial Bank"),
    (r"\blloyds bank\b", "Lloyds Bank"),
    (r"\bbarclays\b", "Barclays Bank"),
    (r"\bmartins bank\b", "Martins Bank"),
    (r"\bgeneral post office\b|\bnewport post office\b", "General Post Office"),
    (r"\bsouth wales argus\b", "South Wales Argus"),
    (r"\bwestern mail\b", "Western Mail & Echo"),
    (r"\bjohn dobell\b", "John Dobell & Co. (Wine Merchants)"),
    (r"\bmasters and co\b", "Masters & Co. (The Newport Clothiers)"),
    (r"\bw\.?\s*evans & co\b", "W. Evans & Co. (Bootmakers)"),
    (r"\bgeorge oliver\b", "George Oliver (Bootmaker)"),
    (r"\bstead & simpson\b", "Stead & Simpson (Footwear)"),
    (r"\btrueform\b", "Trueform Boot Co."),
    (r"\bmontague burton\b", "Montague Burton (Tailors)"),
    (r"\bhodges & sons?\b|^hodges\b", "Hodges & Sons (Clothiers)"),
    (r"\bbaker and manhire\b", "Baker & Manhire (Drapers)"),
    (r"\bw\.?h\.?\s*smith\b", "W.H. Smith & Son"),
    (r"\bgreenland\b", "Greenland & Co. (Noah's Ark)"),
    (r"\bcharles joyce\b|\bjoyce (&|and) sons?\b", "Joyce & Sons (Booksellers)"),
    (r"\bbannister & thatcher\b", "Bannister & Thatcher (Chemists)"),
    (r"\ba\.?j\.?\s*esdaile\b|^esdaile\b", "A.J. Esdaile (Opticians)"),
    (r"\bspecsavers\b", "Specsavers Opticians"),
    (r"\bthe optic shop\b", "The Optic Shop"),
    (r"\bg\.?\s*fox & co\b", "G. Fox & Co. (Opticians & Jewellers)"),
    (r"\bl\.?r\.?\s*crouch\b", "L.R. Crouch (Jeweller)"),
    (r"\bh\.?\s*samuel\b", "H. Samuel (Jeweller)"),
    (r"\bwatches of switzerland\b", "Watches of Switzerland"),
    (r"\blovell\b|\blovellls\b", "G.F. Lovell & Co. (Confectioners & Cafe)"),
    (r"\ba\.?w\.?\s*bland\b|\bw\.?a\.?\s*bland\b|\bo\.?g\.?\s*bland\b", "Bland's (Confectioners & Silver Grill)"),
    (r"\bedward hall\b", "Edward Hall & Sons (Grocers)"),
    (r"\bthomas cordey\b|\bcordey'?s stores\b", "Cordey's Supply Stores"),
    (r"\bmaypole dairy\b", "Maypole Dairy Co."),
    (r"\bmac fisheries\b", "Mac Fisheries"),
    (r"\bgreggs\b", "Greggs"),
    (r"\bmcdonald's\b", "McDonald's"),
    (r"\bwimpy\b", "Wimpy Bar"),
    (r"\bsubway\b", "Subway"),
    (r"\bpopadoms\b", "Popadoms Indian Restaurant"),
    (r"\ble pub\b|\ble public space\b", "Le Pub"),
    (r"\bmccann's\b", "McCann's Rock N Ale Bar"),
    (r"\btiny rebel\b", "Tiny Rebel"),
    (r"\bdavis,?\s*lloyd\b|\bdavis and lloyd\b|\bdavis and justice\b", "Davis, Lloyd & Wilson (Solicitors)"),
    (r"\bemmanuel,?\s*marks\b", "Emmanuel, Marks & Cocker (Solicitors)"),
    (r"\bfawckner,?\s*habershon\b", "Fawckner, Habershon & Co. (Architects)"),
    (r"\bprincipality\b", "Principality Building Society"),
    (r"\bprovincial building society\b", "Provincial Building Society"),
    (r"\bcareers wales\b", "Careers Wales"),
    (r"\banglian windows\b", "Anglian Windows"),
    (r"\bwallace (& )?jones\b", "Wallace & Jones (House Furnishers)"),
    (r"\bf\.?\s*jay & co\b|\bjay's\s+furnishing\b", "Jay's Furnishing Stores"),
    (r"\bjohn hall \(tools\)\b", "John Hall (Tools) Ltd"),
    (r"\bsinger (manufacturing|sewing)\b", "Singer Sewing Machine Co."),
    (r"\bfussells sports\b", "Fussells Sports"),
    (r"\bwilliam hill\b", "William Hill"),
    (r"\bbetfred\b", "Betfred"),
    (r"\bstardust\b", "Stardust Amusements"),
    (r"\bsalisbury'?s\b", "Salisburys (Handbags & Leather)"),
    (r"\bbritish home stores\b", "British Home Stores (BHS)"),
    (r"\brichard shops\b", "Richard Shops"),
    (r"\bwillsons\b", "Willsons (Gowns)"),
    (r"\bg\.?a\.?\s*dunn\b|\bdunn & co\b", "G.A. Dunn & Co. (Hatters & Menswear)"),
    (r"\bnapper'?s?\b|\bpeter napper\b|\bcharles.*napper\b|\bedwin napper\b", "Napper's (Grocer & Confectioner)"),
    (r"\bdavid harrhy\b", "David Harrhy (Wine Merchant)"),
    (r"\bedgar fennell\b", "Edgar Fennell (Fishmonger)"),
    (r"\bh\.?\s*phillips\b", "H. Phillips (Tobacconist)"),
    (r"\bhenry dew\b", "Henry Dew (Draper)"),
    (r"\be\.?\s*g\.?\s*taylor\b|\btaylor and gait\b|\bgeorge taylor & co\b", "Taylor's / E.G. Taylor & Sons (Drapers)"),
    (r"\blloyd (&|and) yorath\b|\bj\.?l\.?\s*lloyd\b", "Lloyd & Yorath (Brewers & Wine Merchants)"),
]
COMPILED_CANON = [(re.compile(p, re.I), name) for p, name in CANONICAL_PATTERNS]

CHAMBER_HEADER_RE = re.compile(
    r"^(emlyn|mercantile|queen's|king's|griffin|kelvin|winchester|pembroke|pembroke chanbers|imperial|shaftesbury|castle|central|prince's|princes)\s+chambers.*$|^noah's ark corridor$|^savoy buildings$",
    re.I
)

def canonicalize_name(name_line, full_chunk=""):
    txt = f"{name_line} {full_chunk}".strip()
    for rx, cname in COMON_CANON(txt):
        return cname
    # Clean trailing punctuation/question marks
    c = re.sub(r"\?+$", "", name_line.strip())
    c = re.sub(r"\s+\(.*?\)$", "", c).strip()
    return c

def COMON_CANON(txt):
    for rx, cname in COMPILED_CANON:
        if rx.search(txt):
            return [(rx, cname)]
    return []

def extract_occupants(val, address):
    """
    Split a cell into 1 or more distinct business occupants:
    Returns list of dicts: {name, canonical, sector, subtrade, is_upper_or_chamber, chamber_name}
    """
    lines = [l.strip() for l in val.splitlines() if l.strip()]
    if not lines:
        return []

    # Check if whole cell is a single non-trading state
    st = check_non_trading_status(val)
    if st:
        return []

    occupants = []
    chamber_ctx = "Prince's Chambers" if address == "Prince's Chambers" else None
    i = 0
    while i < len(lines):
        line = lines[i]
        # Check if line is a Chambers header
        if CHAMBER_HEADER_RE.match(line):
            chamber_ctx = line.split("(")[0].strip().replace("Chanbers", "Chambers")
            i += 1
            continue
        if line.lower() in ("upstairs", "upstairs?", "second floor", "above shop", "basement"):
            if occupants:
                occupants[-1]["is_upper"] = True
            i += 1
            continue

        # Check if line itself is a complete single-line known institution (like "General Post Office", "Principality Building Society", "Western Mail Offices", "Plaid Cymru")
        sec1, sub1 = classify_chunk(line)
        is_standalone_inst = any(k in line.lower() for k in [
            "bank", "post office", "building society", "argus", "western mail", "evening post",
            "king's head", "carpenters arms", "carpenter's arms", "bunch of grapes", "old ship",
            "greyhound", "tredegar arms", "old green hotel", "bridge hotel", "heathcock",
            "masonic hall", "county club", "british home stores", "marks and spencer",
            "watches of switzerland", "salisbury's handbags", "rediffusion", "anglian windows",
            "trueform boot", "rialto cinema", "electric theatre", "plaid cymru", "bbc cymru",
            "tote offices", "st anne's hospice", "le pub", "le public space", "national fur co"
        ])

        if i + 1 < len(lines) and not CHAMBER_HEADER_RE.match(lines[i + 1]):
            next_line = lines[i + 1]
            # Does next_line look like a trade description, proprietor, or location note rather than a separate standalone institution?
            next_is_inst = any(k in next_line.lower() for k in [
                "bank", "post office", "building society", "western mail", "principality",
                "british home stores", "plaid cymru"
            ])
            if not (is_standalone_inst and next_is_inst):
                chunk = f"{line}\n{next_line}"
                sec, sub = classify_chunk(chunk)
                if sec not in ("UNCLASSIFIED", "Vacant", "Rebuilding", "Unknown", "Demolished", "Market/Residential"):
                    is_up = bool(chamber_ctx) or any(k in chunk.lower() for k in ["chambers", "upstairs", "above ", "second floor", "basement"])
                    ch_match = re.search(r"\(([A-Za-z']+\s+Chambers)\)", chunk, re.I)
                    ch_name = ch_match.group(1) if ch_match else chamber_ctx
                    cname = canonicalize_name(line, chunk)
                    occupants.append({
                        "raw_name": line,
                        "canonical": cname,
                        "sector": sec,
                        "subtrade": sub,
                        "is_upper": is_up or (len(occupants) > 0 and i >= 2),
                        "chamber": ch_name,
                    })
                    i += 2
                    continue

        # Single line fallback
        if sec1 in SECTORS:
            is_up = bool(chamber_ctx) or (len(occupants) > 0 and i >= 2)
            cname = canonicalize_name(line, line)
            occupants.append({
                "raw_name": line,
                "canonical": cname,
                "sector": sec1,
                "subtrade": sub1,
                "is_upper": is_up,
                "chamber": chamber_ctx,
            })
        i += 1

    # If multi-line cell yielded nothing via pair-splitting, classify whole cell as 1 primary occupant
    if not occupants:
        sec, sub = classify_chunk(val)
        if sec in SECTORS:
            cname = canonicalize_name(lines[0], val)
            occupants.append({
                "raw_name": lines[0],
                "canonical": cname,
                "sector": sec,
                "subtrade": sub,
                "is_upper": bool(chamber_ctx),
                "chamber": chamber_ctx,
            })

    return occupants

def main():
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))

    cols = []
    side = "East"
    for i, h in enumerate(rows[1]):
        if i < 2:
            continue
        if i < len(rows[0]) and "Left side up" in rows[0][i]:
            side = "West"
        h_clean = h.strip()
        if h_clean:
            cols.append((i, h_clean, side))
        elif i == 95:
            cols.append((i, "Prince's Chambers", side))

    # Determine first active year of every column so we know when a plot exists
    first_seen = {}
    last_seen = {}
    for i, addr, s in cols:
        yrs = []
        for r in rows[2:]:
            if len(r) <= i or not r[1].strip():
                continue
            v = r[i].strip()
            if v and v.upper() not in ("UNKNOWN", "?", "BLANK", "BLANK?"):
                yrs.append(int(r[1].strip()))
        first_seen[addr] = min(yrs) if yrs else 9999
        last_seen[addr] = max(yrs) if yrs else 0

    unclassified = collections.Counter()
    sector_counts = collections.Counter()
    subtrade_counts = collections.Counter()

    # Yearly structures
    yearly_plots = {}
    yearly_distinct_biz = {}
    all_plot_records = []
    csv_audit_rows = []

    # Longevity tracking: canonical_name -> {years: set(), addresses: set(), sector: Counter, first_raw: str}
    biz_lifespans = collections.defaultdict(lambda: {
        "years": set(), "addresses": set(), "sectors": collections.Counter(), "subtrades": collections.Counter()
    })

    # Chambers tracking
    chambers_stats = collections.defaultdict(lambda: {
        "years": set(), "address": set(), "tenants": set(), "subtrades": collections.Counter()
    })

    # Multi-plot businesses tracking: (year, canonical) -> count of plots
    yearly_biz_plots = collections.defaultdict(int)

    for r in rows[2:]:
        if len(r) < 2 or not r[1].strip():
            continue
        yr = int(r[1].strip())
        y_plot = collections.Counter()
        y_sub = collections.Counter()
        y_biz_seen = {}  # canonical -> sector
        y_upper_count = 0
        y_total_occupants = 0

        for idx_order, (i, addr, side_name) in enumerate(cols):
            val = r[i].strip() if i < len(r) else ""

            # Check if plot was permanently demolished by this year
            dem_info = DEMOLISHED_PLOTS.get(addr)
            if not val:
                if dem_info and yr >= dem_info[0]:
                    state = "Demolished"
                    sub = dem_info[1]
                else:
                    state = "Blank"
                    sub = "Blank"
                y_plot[state] += 1
                if yr in (1850, 1910, 1960, 2026):
                    all_plot_records.append((yr, idx_order, addr, side_name, state, sub, ""))
                continue

            # Classify primary ground-floor trade
            lines = [l.strip() for l in val.splitlines() if l.strip()]
            primary_chunk = "\n".join(lines[:2]) if len(lines) >= 2 else lines[0]
            sec, sub = classify_chunk(primary_chunk)
            if sec in ("UNCLASSIFIED", "Unknown", "Vacant", "Rebuilding") and len(lines) > 2:
                sec_full, sub_full = classify_chunk(val)
                if sec_full in SECTORS:
                    sec, sub = sec_full, sub_full
            if sec == "UNCLASSIFIED":
                sec_full, sub_full = classify_chunk(val)
                if sec_full != "UNCLASSIFIED":
                    sec, sub = sec_full, sub_full
                else:
                    unclassified[val.replace("\n", " // ")] += 1

            # Note: if explicitly marked Demolition in 1935/1972
            if sec == "Demolished" or (dem_info and yr >= dem_info[0] and sec in ("Blank", "Unknown")):
                sec = "Demolished"

            sector_counts[sec] += 1
            if sec in SECTORS:
                subtrade_counts[sub] += 1

            y_plot[sec] += 1
            if sec in SECTORS:
                y_sub[sub] += 1

            csv_audit_rows.append([yr, addr, side_name, sec, sub, lines[0] if lines else "", val.replace("\n", " | ")])

            # Detect any named Chambers mentioned anywhere in the cell
            for ch_m in re.finditer(r"\b(Emlyn|Mercantile|Queen's|King's|Griffin|Kelvin|Winchester|Pembroke|Imperial|Shaftesbury|Castle|Central|Prince's|Princes|High Street|Martins Bank)\s+Chambers?\b|\bPembroke Chanbers\b|\bNoah's Ark Corridor\b|\bSavoy Buildings\b", val, re.I):
                raw_ch = ch_m.group(0).replace("Chanbers", "Chambers").replace("Princes ", "Prince's ")
                # Title-case cleanly
                raw_ch = " ".join(w.capitalize() if "'" not in w else w[0].upper() + w[1:] for w in raw_ch.split())
                cs_direct = chambers_stats[raw_ch]
                cs_direct["years"].add(yr)
                cs_direct["address"].add(addr)

            if yr in (1850, 1910, 1960, 2026):
                short_label = lines[0][:36] if lines else ""
                all_plot_records.append((yr, idx_order, addr, side_name, sec, sub, short_label))

            # Extract ground-floor primary business (Metric B: distinct ground-floor businesses)
            # Note: upper-floor / Chambers mentions are tracked qualitatively only, as the survey focused on ground-floor shops.
            occs = extract_occupants(val, addr)
            for occ_idx, occ in enumerate(occs):
                cname = occ["canonical"]
                if not cname or len(cname) < 2:
                    continue

                if occ["chamber"]:
                    cs = chambers_stats[occ["chamber"]]
                    cs["years"].add(yr)
                    cs["address"].add(addr)
                    cs["tenants"].add(cname)
                    cs["subtrades"][occ["subtrade"]] += 1

                # Only include primary ground-floor businesses in quantitative counts, longevity & churn
                if occ_idx == 0 and not occ["is_upper"] and addr != "Prince's Chambers":
                    y_total_occupants += 1
                    y_biz_seen[cname] = occ["sector"]
                    yearly_biz_plots[(yr, cname)] += 1

                    bl = biz_lifespans[cname]
                    bl["years"].add(yr)
                    bl["addresses"].add(addr)
                    bl["sectors"][occ["sector"]] += 1
                    bl["subtrades"][occ["subtrade"]] += 1

        # Summarize year
        active_plots = sum(y_plot[s] for s in SECTORS)
        yearly_plots[yr] = {
            "active_plots": active_plots,
            "sectors": {s: y_plot[s] for s in SECTORS},
            "subtrades": dict(y_sub),
            "vacant": y_plot["Vacant"],
            "rebuilding": y_plot["Rebuilding"],
            "market_res": y_plot["Market/Residential"],
            "demolished": y_plot["Demolished"],
            "unknown": y_plot["Unknown"],
            "blank": y_plot["Blank"],
            "distinct_businesses": len(y_biz_seen),
            "total_occupant_entries": y_total_occupants,
            "upper_floor_entries": y_upper_count,
            "multi_plot_businesses": sum(1 for (y2, cn), cnt in yearly_biz_plots.items() if y2 == yr and cnt >= 2),
            "plots_in_multi_plot_biz": sum(cnt for (y2, cn), cnt in yearly_biz_plots.items() if y2 == yr and cnt >= 2),
        }

        y_distinct_by_sec = collections.Counter(y_biz_seen.values())
        yearly_distinct_biz[yr] = dict(y_distinct_by_sec)

    print("Sector counts across all non-empty plot-years:")
    for k, v in sector_counts.most_common():
        print(f"  {v:5d} | {k}")
    print(f"\nUnclassified unique strings: {len(unclassified)} (total instances: {sum(unclassified.values())})")
    for k, v in unclassified.most_common(40):
        print(f"  {v:3d} | {k}")

    # Build top longest-running businesses
    longevity_list = []
    for cname, info in biz_lifespans.items():
        if cname.lower() in ("office", "vacant", "void", "unknown", "card shop", "cardshops", "newsagent"):
            continue
        yrs = sorted(info["years"])
        longevity_list.append({
            "name": cname,
            "total_years": len(yrs),
            "start_year": yrs[0],
            "end_year": yrs[-1],
            "span": yrs[-1] - yrs[0] + 1,
            "sector": info["sectors"].most_common(1)[0][0],
            "subtrade": info["subtrades"].most_common(1)[0][0],
            "addresses": sorted(info["addresses"]),
        })
    longevity_list.sort(key=lambda x: (-x["total_years"], x["start_year"]))

    # Compute decade-by-decade churn/turnover (1850s to 2020s)
    # Compare active business set at start of decade vs end of decade (or year-over-year entry/exit rate)
    decade_churn = []
    for dec in range(1850, 2030, 10):
        y_start = dec
        y_end = min(dec + 9, 2026)
        # Collect distinct ground-floor+chamber businesses in y_start and y_end
        b_start = {cn for cn, inf in biz_lifespans.items() if y_start in inf["years"] and cn.lower() != "office"}
        b_end = {cn for cn, inf in biz_lifespans.items() if y_end in inf["years"] and cn.lower() != "office"}
        survived = len(b_start & b_end)
        survival_pct = round(100.0 * survived / len(b_start), 1) if b_start else 0.0
        new_arrivals = len(b_end - b_start)
        # Also compute average vacancy rate across decade
        dec_yrs = [y for y in range(y_start, y_end + 1) if y in yearly_plots]
        avg_active = sum(yearly_plots[y]["active_plots"] for y in dec_yrs) / len(dec_yrs)
        avg_vac = sum(yearly_plots[y]["vacant"] for y in dec_yrs) / len(dec_yrs)
        vac_pct = round(100.0 * avg_vac / (avg_active + avg_vac), 1) if (avg_active + avg_vac) > 0 else 0.0
        decade_churn.append({
            "decade": f"{dec}s",
            "start_year": y_start,
            "end_year": y_end,
            "biz_start": len(b_start),
            "biz_end": len(b_end),
            "survived": survived,
            "survival_rate_pct": survival_pct,
            "new_arrivals": new_arrivals,
            "avg_active_plots": round(avg_active, 1),
            "avg_vacant_plots": round(avg_vac, 1),
            "vacancy_rate_pct": vac_pct,
        })

    # Chambers summary
    chambers_list = []
    for ch, inf in chambers_stats.items():
        yrs = sorted(inf["years"])
        chambers_list.append({
            "chamber": ch,
            "addresses": sorted(inf["address"]),
            "start_year": yrs[0],
            "end_year": yrs[-1],
            "years_recorded": len(yrs),
            "distinct_tenants": len(inf["tenants"]),
            "top_trades": inf["subtrades"].most_common(4),
        })
    chambers_list.sort(key=lambda x: -x["years_recorded"])

    # Snapshots for Strip Map (1850, 1910, 1960, 2026)
    snapshots = {str(y): [] for y in (1850, 1910, 1960, 2026)}
    for yr, idx_order, addr, side_name, sec, sub, label in all_plot_records:
        snapshots[str(yr)].append({
            "order": idx_order,
            "address": addr,
            "side": side_name,
            "sector": sec,
            "subtrade": sub,
            "label": label,
            "landmark_after": LANDMARKS_AFTER.get(addr, ""),
        })

    summary = {
        "sectors": SECTORS,
        "column_metadata": [
            {"order": idx, "address": addr, "side": s, "first_seen": first_seen[addr], "last_seen": last_seen[addr],
             "landmark_after": LANDMARKS_AFTER.get(addr, "")}
            for idx, (i, addr, s) in enumerate(cols)
        ],
        "yearly": {str(k): v for k, v in sorted(yearly_plots.items())},
        "yearly_distinct_by_sector": {str(k): v for k, v in sorted(yearly_distinct_biz.items())},
        "top_longevity": longevity_list[:120],
        "decade_churn": decade_churn,
        "chambers": chambers_list,
        "snapshots": snapshots,
        "subtrade_totals": dict(subtrade_counts.most_common()),
    }

    with open(OUT_SUMMARY_JSON, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    with open(OUT_RECORDS_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Year", "Address", "Side", "Macro_Sector_or_State", "Sub_Trade", "Primary_Occupant", "Full_Cell_Text"])
        w.writerows(csv_audit_rows)

    print(f"\nSaved {OUT_SUMMARY_JSON} and {OUT_RECORDS_CSV} ({len(csv_audit_rows)} rows) successfully.")
    print("\nTop 15 Longest-Running High Street Businesses/Institutions:")
    for item in longevity_list[:15]:
        print(f"  {item['total_years']:3d} yrs ({item['start_year']}–{item['end_year']}) | {item['name']:42s} | {item['sector']}")

    print("\nDecade Churn & Vacancy Summary:")
    for d in decade_churn:
        print(f"  {d['decade']}: active={d['avg_active_plots']:4.1f}, vac={d['avg_vacant_plots']:4.1f} ({d['vacancy_rate_pct']:4.1f}%), survival={d['survival_rate_pct']:4.1f}% ({d['survived']}/{d['biz_start']})")

    print("\nNamed Upper-Floor Chambers:")
    for c in chambers_list[:12]:
        print(f"  {c['chamber']:22s} ({','.join(c['addresses'])}): {c['start_year']}–{c['end_year']} ({c['years_recorded']}y, {c['distinct_tenants']} tenants)")

if __name__ == "__main__":
    main()
