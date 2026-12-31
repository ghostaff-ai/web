#!/bin/bash
# Downloads the scene's models (1k .blend) and textures (2k jpg) from Poly Haven (CC0) into
# render/assets. Skips what is already there. Uses curl: Python's own TLS fails on some Macs.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
models=(Camera_01 cardboard_box_01 decorative_book_set_01 drawer_cabinet hand_truck long_life_food
  modern_arm_chair_01 modern_ceiling_lamp_01 modern_coffee_table_02 office_notepads plastic_crate_01
  potted_plant_01 potted_plant_02 potted_plant_04 russian_food_cans_01 sofa_02 stationery_supplies
  steel_frame_shelves_01 wooden_crate_02 wooden_display_shelves_01
  hanging_picture_frame_01 hanging_picture_frame_02 hanging_picture_frame_03 wall_clock wooden_bookshelf_worn
  modern_wooden_cabinet desk_lamp_arm_01 binder_notebook planter_pot_clay book_encyclopedia_set_01
  hanging_industrial_lamp steel_frame_shelves_02 mounted_fluorescent_lights mid_century_lounge_chair
  CashRegister_01 standing_chalkboard_01 clipboard vintage_stapler tea_set_01 standing_picture_frame_01
  wine_bottles_01 wicker_basket_01 wicker_basket_02 food_apple_01 lemon yellow_onion wooden_crate_01
  wooden_ladder plastic_crate_02 dining_chair_02 wooden_table_02 postcard_set_01 Shelf_01 CoffeeCart_01
  bananas food_avocado_01 food_kiwi_01 food_lime_01 food_pomegranate_01 sweet_potato croissant hamburger_buns
  CheeseBox_01 jug_01 ceramic_pot metal_jug Barrel_01 painted_wooden_shelves vintage_cabinet_01
  plastic_crate_03 industrial_pastic_container barrel_03 metal_jerrycan plastic_jerrycan compost_bags
  multi_cleaner_5_litre WetFloorSign_01 plastic_broom industrial_storage_cart steel_frame_shelves_03
  korean_fire_extinguisher_01 metal_toolbox medical_box)
textures=(laminate_floor_02 grey_oak_veneer_01 marble_01 concrete_floor_02 asphalt_floor beige_wall_001 poly_wool_herringbone
  wooden_panels concrete_block_wall painted_plaster_wall brick_wall_02
  smooth_concrete_floor long_white_tiles terracotta_floor_tiles white_planks_clean old_wood_floor)
get() { [ -s "$2" ] || { mkdir -p "$(dirname "$2")"; curl -sf -A ghostaff-render "$1" -o "$2"; }; }
for kind in ph tex; do
  dest="$here/assets/$kind"
  if [ $kind = ph ]; then ids=("${models[@]}"); res=1k; else ids=("${textures[@]}"); res=2k; fi
  for i in "${ids[@]}"; do get "https://api.polyhaven.com/files/$i" "$dest/files/$i.json"; done
  python3 -I "$here/fetch.py" $kind "$dest" $res "${ids[@]}" | while read -r url path; do get "$url" "$path"; done
done
echo "assets in $here/assets"
