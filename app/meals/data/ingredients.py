"""Ingredient catalogue. One line each:  slug | name | kind | halal | allergens | S=staple | note

kind:   plant, dairy, egg, meat, fish, shellfish, other
halal:  halal, haram, check   (meat is assumed to be bought halal-certified)
"""

CATALOGUE = """
# --- pantry staples (assumed to be in most kitchens) ---
salt|salt|plant|halal||S|
black-pepper|black pepper|plant|halal||S|
vegetable-oil|vegetable oil|plant|halal||S|
water|water|plant|halal||S|
sugar|sugar|plant|halal||S|
turmeric|turmeric powder|plant|halal||S|
red-chili-powder|red chili powder|plant|halal||S|
ground-cumin|ground cumin|plant|halal||S|
ground-coriander|ground coriander|plant|halal||S|
garam-masala|garam masala|plant|halal||S|
paprika|paprika|plant|halal||S|
dried-oregano|dried oregano|plant|halal||S|
cumin-seeds|cumin seeds|plant|halal||S|
# --- meat ---
chicken-bone-in|bone-in chicken pieces|meat|halal||
chicken-thigh|boneless chicken thigh|meat|halal||
chicken-breast|chicken breast|meat|halal||
chicken-mince|chicken mince|meat|halal||
beef-mince|beef mince|meat|halal||
beef-sirloin|thinly sliced beef (sirloin or flank)|meat|halal||
pork-mince|pork mince|meat|haram|||Pork is not halal.
pancetta|pancetta|meat|haram|||Pancetta is cured pork and is not halal.
beef-bacon|beef bacon|meat|halal||
turkey-bacon|turkey bacon|meat|halal||
# --- dairy and eggs ---
eggs|eggs|egg|halal|egg||
milk|milk|dairy|halal|milk||
butter|butter|dairy|halal|milk||
ghee|ghee|dairy|halal|milk||
yogurt|plain yogurt|dairy|halal|milk||
cream|single cream|dairy|halal|milk||
paneer|paneer|dairy|halal|milk||
cheddar|cheddar cheese|dairy|check|milk||Many cheeses are set with animal rennet. Look for a halal-certified or vegetarian-rennet cheese.
parmesan|parmesan|dairy|check|milk||Traditional parmesan is made with animal rennet. Look for a halal-certified or vegetarian-rennet version.
feta|feta|dairy|check|milk||Some feta is set with animal rennet. Look for a halal-certified or vegetarian-rennet version.
# --- plant milks and substitutes ---
coconut-milk|coconut milk|plant|halal||
oat-milk|oat milk|plant|halal|gluten||Choose certified gluten-free oat milk if you avoid gluten.
soy-milk|soy milk|plant|halal|soy||
almond-milk|almond milk|plant|halal|tree_nut||
tofu-firm|firm tofu|plant|halal|soy||
# --- vegetables, herbs, fruit ---
garlic|garlic|plant|halal||
ginger|fresh ginger|plant|halal||
onion|onion|plant|halal||
red-onion|red onion|plant|halal||
spring-onion|spring onions|plant|halal||
tomato|tomatoes|plant|halal||
tomato-canned|canned chopped tomatoes|plant|halal||
green-chili|green chili|plant|halal||
thai-chili|bird's-eye chilies|plant|halal||
dried-red-chili|dried red chilies|plant|halal||
chili-flakes|chili flakes|plant|halal||
potato|potatoes|plant|halal||
cauliflower|cauliflower|plant|halal||
spinach|fresh spinach|plant|halal||
carrot|carrots|plant|halal||
celery|celery|plant|halal||
bell-pepper|bell pepper|plant|halal||
broccoli|broccoli|plant|halal||
mushrooms|mushrooms|plant|halal||
cucumber|cucumber|plant|halal||
avocado|ripe avocados|plant|halal||
lettuce|lettuce leaves|plant|halal||
banana|banana|plant|halal||
pear|pear|plant|halal||
lemon|lemon|plant|halal||
lemon-juice|lemon juice|plant|halal||
lime|lime|plant|halal||
apple-juice|apple juice|plant|halal||
frozen-peas|frozen peas|plant|halal||
olives-black|black olives|plant|halal||
fresh-coriander|fresh coriander|plant|halal||
fresh-parsley|fresh parsley|plant|halal||
fresh-mint|fresh mint|plant|halal||
curry-leaves|curry leaves|plant|halal||
holy-basil|holy basil|plant|halal||
thai-basil|Thai basil|plant|halal||
kaffir-lime-leaves|kaffir lime leaves|plant|halal||
lemongrass|lemongrass|plant|halal||
galangal|galangal|plant|halal||
# --- grains, pulses, bread, pasta ---
basmati-rice|basmati rice|plant|halal||
short-grain-rice|short-grain rice|plant|halal||
arborio-rice|arborio rice|plant|halal||
long-grain-rice|long-grain rice|plant|halal||
cooked-rice|cooked cold rice|plant|halal||
red-lentils|red lentils|plant|halal||
toor-dal|toor dal (split pigeon peas)|plant|halal||
brown-lentils|brown lentils|plant|halal||
chickpeas-canned|canned chickpeas|plant|halal||
kidney-beans-canned|canned kidney beans|plant|halal||
flattened-rice|thick flattened rice (poha)|plant|halal||
semolina|semolina (suji)|plant|halal|gluten||
bulgur|fine bulgur wheat|plant|halal|gluten||
quinoa|quinoa|plant|halal||
rolled-oats|rolled oats|plant|halal|gluten||Oats are often processed alongside wheat. Choose certified gluten-free oats if you avoid gluten.
flour|plain flour|plant|halal|gluten||
gf-flour|gluten-free flour blend|plant|halal|||Gluten-free products can contain other allergens such as milk, egg or soy. Check the label.
bread|bread|plant|halal|gluten||
gf-bread|gluten-free bread|plant|halal|||Gluten-free products can contain other allergens such as milk, egg or soy. Check the label.
spaghetti|spaghetti|plant|halal|gluten||
penne|penne|plant|halal|gluten||
gf-pasta|gluten-free pasta|plant|halal|||Gluten-free products can contain other allergens such as milk, egg or soy. Check the label.
egg-noodles|egg noodles|egg|halal|egg,gluten||
rice-noodles|rice noodles|plant|halal||
tortilla-flour|flour tortillas|plant|halal|gluten||
corn-tortilla|corn tortillas|plant|halal|||Check the label, as some corn tortillas contain wheat.
pita|pita breads|plant|halal|gluten||
burger-bun|burger buns|plant|halal|gluten||Check the label for milk or sesame.
cornflour|cornflour|plant|halal||
baking-powder|baking powder|plant|halal||
# --- nuts and seeds ---
almonds|almonds|plant|halal|tree_nut||
pistachios|pistachios|plant|halal|tree_nut||
cashews|cashews|plant|halal|tree_nut||
peanuts|peanuts|plant|halal|peanut||
sesame-seeds|sesame seeds|plant|halal|sesame||
tahini|tahini|plant|halal|sesame||
sesame-oil|sesame oil|plant|halal|sesame||
# --- sauces, spices, other ---
soy-sauce|soy sauce|plant|check|soy,gluten||Some brands contain a little alcohol from fermentation. A halal-certified soy sauce avoids the question.
coconut-aminos|coconut aminos|plant|halal||
fish-sauce|fish sauce|fish|halal|fish||
oyster-sauce|oyster sauce|shellfish|check|shellfish,gluten||Shellfish is regarded differently by different schools of Islamic law, so check what your own school says. Some brands also contain soy.
hoisin-sauce|hoisin sauce|plant|halal|soy,gluten||
mushroom-oyster-sauce|vegetarian mushroom "oyster" sauce|plant|halal|soy,gluten||
mirin|mirin|plant|haram|||Mirin is a rice wine with alcohol.
rice-vinegar|rice vinegar|plant|halal||
green-curry-paste|green curry paste|shellfish|check|shellfish||Most brands contain shrimp paste. Shellfish is regarded differently by different schools of Islamic law.
green-curry-paste-vegan|shrimp-free green curry paste|plant|halal|||Read the label: some brands are not shrimp-free.
dashi-granules|dashi granules|fish|halal|fish||
white-wine|white wine|plant|haram|||Wine contains alcohol.
vegetable-stock-cube|vegetable stock cubes|plant|halal||
honey|honey|other|halal||
olive-oil|olive oil|plant|halal||
mustard-seeds|mustard seeds|plant|halal||
cinnamon-stick|cinnamon stick|plant|halal||
ground-cinnamon|ground cinnamon|plant|halal||
cardamom-pods|green cardamom pods|plant|halal||
cloves-whole|whole cloves|plant|halal||
bay-leaf|bay leaves|plant|halal||
kasuri-methi|dried fenugreek leaves (kasuri methi)|plant|halal||
# --- added in batch 2 ---
apple|apples|plant|halal||
grapes|grapes|plant|halal||
chaat-masala|chaat masala|plant|halal||
custard-powder|custard powder|plant|halal|||Some custard powders contain milk solids. Check the label.
okra|okra|plant|halal||
mango-pulp|mango pulp|plant|halal||
gram-flour|gram (chickpea) flour|plant|halal||
eggplant|eggplants|plant|halal||
sumac|sumac|plant|halal||
tuna-canned|canned tuna|fish|halal|fish||
mayonnaise|mayonnaise|egg|halal|egg||
macaroni|macaroni|plant|halal|gluten||
cocoa-powder|cocoa powder|plant|halal||
berries-frozen|frozen mixed berries|plant|halal||
granola|granola|plant|halal|gluten,tree_nut||Granola often contains oats and nuts. Check the label.
fresh-basil|fresh basil|plant|halal||
mozzarella|mozzarella|dairy|check|milk||Some mozzarella is set with animal rennet. Look for a halal-certified or vegetarian-rennet version.
cabbage|cabbage|plant|halal||
sweetcorn-canned|canned sweetcorn|plant|halal||
miso-paste|miso paste|plant|check|soy,gluten||Some miso contains a little alcohol. Look for a halal-certified brand. Gluten is flagged to be safe, because some miso is made with barley.
udon-noodles|udon noodles|plant|halal|gluten||
kimchi|kimchi|fish|check|fish,shellfish||Kimchi is usually made with fish sauce or shrimp and sometimes other seasonings. Check the label for alcohol and animal ingredients.
black-beans-canned|canned black beans|plant|halal||
leek|leeks|plant|halal||
# --- added in batch 3 ---
sweet-potato|sweet potatoes|plant|halal||
zucchini|zucchini (courgette)|plant|halal||
green-beans|green beans|plant|halal||
bean-sprouts|bean sprouts|plant|halal||
mango|ripe mango|plant|halal||
orange|oranges|plant|halal||
dates|soft dates|plant|halal||
raisins|raisins|plant|halal||
walnuts|walnuts|plant|halal|tree_nut||
peanut-butter|peanut butter|plant|halal|peanut||
desiccated-coconut|desiccated coconut|plant|halal||
condensed-milk|sweetened condensed milk|dairy|halal|milk||
dark-chocolate|dark chocolate|plant|halal|milk,soy||Many dark chocolates contain traces of milk or soy. Check the label.
vanilla-extract|vanilla extract|plant|check|||Most vanilla extract is made with alcohol. Choose an alcohol-free vanilla, or leave it out.
dijon-mustard|Dijon mustard|plant|check|||Traditional Dijon mustard contains white wine. Choose a wine-free mustard.
dried-thyme|dried thyme|plant|halal||
tea-leaves|black tea leaves or tea bags|plant|halal||
instant-coffee|instant coffee|plant|halal||
ketchup|tomato ketchup|plant|halal||
zaatar|za'atar|plant|halal|sesame||
glutinous-rice|glutinous (sticky) rice|plant|halal||
glass-noodles|sweet potato glass noodles|plant|halal||
nori|nori seaweed sheets|plant|halal||
panko|panko breadcrumbs|plant|halal|gluten||
baguette|baguette|plant|halal|gluten||
puff-pastry|puff pastry|plant|halal|gluten,milk||Some brands are dairy-free, but many contain butter. Check the label.
shortcrust-pastry|shortcrust pastry|plant|halal|gluten,milk||Some brands are dairy-free, but many contain butter. Check the label.
gruyere|gruyere or emmental|dairy|check|milk||Traditional Swiss cheeses are set with animal rennet. Look for a halal-certified or vegetarian-rennet cheese.
turkey-ham|turkey ham|meat|halal||
ice-cream|vanilla ice cream|dairy|check|milk,egg||Some ice cream contains gelatin or alcohol-based flavouring. Look for a halal-certified one.
gochujang|gochujang (Korean chili paste)|plant|check|soy,gluten||Some gochujang contains a little alcohol. Look for a halal-certified brand.
# --- added in batch 4 ---
vermicelli|vermicelli|plant|halal|gluten||
lamb-chunks|lamb or mutton pieces|meat|halal||
lamb-mince|lamb mince|meat|halal||
ajwain|carom seeds (ajwain)|plant|halal||
tomato-paste|tomato paste|plant|halal||
rose-water|rose water|plant|halal|||Choose a food-grade rose water. Some products contain alcohol, so check the label.
puffed-rice|puffed rice|plant|halal||
baked-beans-canned|canned baked beans|plant|halal||
jam|fruit jam|plant|halal||
salmon-fillet|salmon fillets|fish|halal|fish||
red-curry-paste|red curry paste|shellfish|check|shellfish||Most brands contain shrimp paste. Shellfish is regarded differently by different schools of Islamic law.
red-curry-paste-vegan|shrimp-free red curry paste|plant|halal|||Read the label: some brands are not shrimp-free.
# --- added in batch 5 ---
chana-dal|chana dal (split chickpeas)|plant|halal||
moong-dal|split mung beans (moong dal)|plant|halal||
tamarind-paste|tamarind paste|plant|halal||
prawns|prawns|shellfish|check|shellfish||Shellfish is regarded differently by different schools of Islamic law. Choose according to your own practice.
white-fish-fillet|white fish fillets|fish|halal|fish||
couscous|couscous|plant|halal|gluten||
harissa-paste|harissa paste|plant|halal||
pomegranate-molasses|pomegranate molasses|plant|halal||
phyllo-pastry|phyllo pastry|plant|halal|gluten||
bok-choy|bok choy|plant|halal||
maple-syrup|maple syrup|plant|halal||
cream-cheese|cream cheese|dairy|halal|milk||
mascarpone|mascarpone|dairy|halal|milk||
ricotta|ricotta|dairy|check|milk||Ricotta is made from whey, which can come from cheese set with animal rennet. Look for a halal-certified or vegetarian version.
polenta|polenta (cornmeal)|plant|halal||
jalapeno|jalapeno|plant|halal||
ground-nutmeg|ground nutmeg|plant|halal||
baking-soda|baking soda|plant|halal||
yeast|dried yeast|plant|halal||
white-beans-canned|canned white beans|plant|halal||
"""
