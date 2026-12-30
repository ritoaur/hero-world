"use strict";
/* The Middle Ages' buildings from the low-poly model, in the game's dots: made by pieces3.py. x and y from the plot's
   corner, width, colours, one letter for each dot. The model is MirageML/lowpoly-game-building: see Credits in the
   README */
const PIECES3 = {
  "timberhouse": [
    0, -18, 63,
    [
      "#000000", "#372118", "#442e21", "#4e3728", "#58402f", "#664a35", "#6b5946", "#776753", "#7d481b", "#817a63",
      "#8c8b74", "#8e6531", "#9d855d", "#9f7841", "#a8997c", "#b0a88c", "#b1894c", "#b2b9ac", "#bb9a62", "#bfb395",
      "#c1a26a", "#cbc09f", "#ccb47f", "#cdc6ae", "#d0e8ba", "#d9d0b7", "#e5dfc5", "#edead3", "#fbfaf9"
    ],
    "...................................................pppppppn........................................." +
        "..............qpljjjhh.......................................................qpjfffff..............." +
        "........................................ne76666665.................................................." +
        ".j.e744444444...................................................e.fa77777754..............rrsrrq...." +
        "...ppppnnnpnnnnnnnnnnlmmcccccfjeeeee.................llljmmmmmmmmmmmmmkmkkkkkkkkkkkkmmcccdbddjeeeee." +
        "...............mkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkmkccdbbbdcfeeee................kkkkkiikkiikkkkkkiiiii" +
        "iiiiiiiiikmccdbbbbddeeeee................mmmmmmmmmmmmmmmmmmmmmmmmmmmkkkkmkccccbbbbdceeee............" +
        "...mkkkkkkkkkkkiikiiiiiiiiiiiikiiikmiccccdbbbddceee...............kkkkkkkkkikiiiiiiiiiiiiiiiiiiiiimc" +
        "cecccbbbbdceee...............kkkkkkiiiiiiiiiiiiiiiiiiiiiiiiiimcceeccdbbbddeee..............lllllllll" +
        "lmmmmmmmmmmmmmmmmmmmmmmmmcceeecdbbbbdcee.............kkkkkkkkkkkkkkkiiiiiiiiiiiiiiiiiiikcceeecdb8bbd" +
        "dee.............kkkkkkiiiiiiiiiiiiiiiiiiiiiiiiiiiikcceeecdd88bbdce............kiiiiiiiiiiiiiiiiiiiii" +
        "iiiiiiiiiiiiikcccddbbb88bbddee...........mmmmmmmmmmmmmkmmmmmmmmmmmmmmmmmmmmkkdccdddddb88bddee......." +
        "....kkkkkkkkkkkkkikkkkkkkkikkkkkkkkkkkgkddcdddddb88bbdce..........kkkkkkkkkkkkkigikkkkkiiikkkkkkkkkk" +
        "kdkdggdddddbb88bdde..........mkkkkkkkkkkkkkiiiiiiiiiiiiiiiiiiiiibkdgdddddbbb88bbdc..........mmmmmmmm" +
        "mmmmmmmmmmmmmmmmmmmmmmmmmmmkkddbbbbbbbb888bdd..........kkkkkkkkkkikkkkkkkkkkkkkkkkkkkkkkkkkkdddddddd" +
        "ddb88bbd.........kkkkkkkkkkkiikkkkkkkkkkkkkkkkkkkkkkkkiddddddddddbb38bdd........kigggggggggggggggggg" +
        "gggggggggggiiiiiiidddddddddddd888bd.......mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmkkkkkkiggddddddddddbd818bd.." +
        "....kiiiiiiiiiiiiiiiiiiiiiiiiiikkkkkkkkkkgdbbddbbbbbbbb8882bdd....gggggggggggggggggggggggggggggggggg" +
        "ggggdggdggddddddddbbb88dd...mkiiiiigggggggggggggggggggggggggggggggigggggggdddddddddddgggg.mkkkkkkkkk" +
        "kkkkkkkkkkkkkkkkkkkkkkkkkkkkikigggggdggggdddddgggggg.mkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkgiggggggd" +
        "dggggggggggggggg.mkkiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiikiggggggdddgggggdggggggdgg...eedddddkkkkiiiiidd" +
        "ddgiiiiggggggggggggggikkcbdddggddggdggddg......44432llllllllj34445jjjjjjjjjjjjjje543ljjfcbbdddddddb5" +
        "37d.......44454nnnlllllj44446jlllllllllllljc322lljjfcddcife32222.........442fnnnnnnnnnnlj646llllllll" +
        "lllllla332jfcdb67aaaelje122.........443fnpnnnnnnnnnn734llllllllllllllf333fc633333337nlf122.........4" +
        "43jppljffjlnppp744lnnnnnnnnnnnnnj344ec42333322hnlf132.........443jpq55885cnppp745lnnnnnnnnnnnnnj444c" +
        "c32333333nnlf232.........343lqqc7bb5cpppp745lppppppppppppnj4442732433333nnnf232.........343lqqfecdbc" +
        "pqqq744lpppppppppppppj4432732434443pnnf232.........342lqqqqpnnppqqq744lpppppppppppppj4432411432222fn" +
        "nf232.........342lqrqqqppqqqqq744npppppppppppppj44332234333336nnf232.........342lqrqqqqqqqqqq744lppp" +
        "ppppppppppj44397666779aefpnf232.........232lqrrrqqqqqqqq744lpppppppppppppj443nnnnnnnnnpppnf232......" +
        "...232jqrrrqqqqqqqq743jnppppppppppppj443ppnnnnnnnnljf9232.........23112456666679995435777799999999a9" +
        "44397665432333232133.........231455443344444434355555555555554444332233334456666233.........232epqqq" +
        "qpnlljff632e74434444444477444aeefjjlllnnnnf233.........232fqqqqqqqqqqqq732lf55255555442fp544nnnnnnnn" +
        "nnnnnf333.........232jqqqqqqqqqqqq742lj55255555553jp544nnnnnnnnnnnnnf333.........232jqqqqqqqqqqqq742" +
        "lj55255555552jp544nnnnnnnnnnnnnf333.........232jqqqqqqqqqqqq742lj55255555552jq444nnnnnnnnnnnnnf333.." +
        ".......232jqqqqqqqqqqqq642lj55255555652jq444nnnnnnnnnnnnnf233.........232jqqqqqqqqqqqq642lj552555559" +
        "52jq444nnnnnnnnnnnnnf233.........232fqqqqqqqqqqqq632lj54bb5555952jq544nnnnnnnnnnnnnf233.......rr232f" +
        "pqqqqqqqqqqq632lj54b85555552jq544nnnnnnnnnnnnne233.......rs221fpqqqqqqqqqqq632lj54b85555552jp544nnnn" +
        "nnnnnnnnne233........s221fpqqqqqqqqqqq631lj54155555552fp544nnnnnnnnnnnnne233........o231kprrrrrrrqqq" +
        "q631lj54155555552fp544nnnnnnnnnnnnna234........a3312467999aaaeef431ee44145555442fp533pnnnppnnnlfea71" +
        "24f.......11110112222233333341124414444444367433776644543355222222.......111100222244335ae6111233144" +
        "44433354332225534d4326543334479............................6666666666d654455656779997699999........." +
        "...........................................99............."
  ],
  "smithy": [
    1, -19, 62,
    [
      "#262629", "#313438", "#43464b", "#4a2712", "#4b3727", "#525d43", "#55555d", "#5f432a", "#666a70", "#685a48",
      "#69695e", "#6d5036", "#708064", "#7d441f", "#7f8284", "#806648", "#817668", "#8d887a", "#8d8f8c", "#996724",
      "#a09e98", "#a9a9a4", "#ac8c68", "#ba7e28", "#c15a0d", "#c2c8ca", "#d09a40", "#d76e03", "#dba32e", "#df8504"
    ],
    ".......pppppppkkie...................................................pppppppiiii...................." +
        "...............................pppppppiiii.....................................................kiiii" +
        "ea6......................................................ieiik866..................................." +
        "...................iikkl866........................................................kkl866..........." +
        ".............................................kkl866................................................." +
        ".......kkl866........................................................kkl866........................." +
        ".............................kikkl866......................................................kiikl866." +
        ".....................................................lllll862......................................." +
        "..............iiieee8888888888888888888888888886622222222222...............8888888888888666666666666" +
        "66666666621111111111111..............888888888886666666666666666666666621111111111111..............8" +
        "88888888886666666666666666666666661111111111111..............eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee81111" +
        "1111111111............88888888888888888888888888888888888811111111111111............6666666666666666" +
        "66666666666666666662211111111111111...........8e8888888888888888888666666666666666211111111111111..." +
        ".......eiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiii21111111111111.........66666666666666666666666666666666" +
        "6666666211111111111112........666666666666666666666666666666666666666211111111111111........88888666" +
        "66666666666666666666666666666666111111111111111......iiiiiiiiiiiiiiiiiiiiiieeeeeeeeeeeeeeeeeee211111" +
        "111111111.....6222222222222226666666666666666666666888882111111111111112....666622222222222222222222" +
        "2222222222222222222111111111111111....8666666622222222222222222222222222222222222111111111111122...8" +
        "eeeeiiiiiiiiiiiiiiiiieeeeeeeeeeeeeeeeeeeeee2111222222222222.6666666666666666666666666666666666666666" +
        "666662222222222222222266666666666666666666666666666666666666666666222222222222222222aa666aaaaaaa6666" +
        "666666666666666222266666662222222222266aaa.........kkkkkiiiiiiiiihhhhhhhhhhhhggggggggggaaaaaacghhhhh" +
        "hhhh........iiigggghhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhiiiiiiiiiiiii.........kkkggggiiiiiiiiiiiiiiiiiii" +
        "iihfff9hiiiiiiiiiiiiiiiiiii.........lllkkkkkkkkkkkkkkkkkkkkkkkkkighggkkkkkkkiiiiiiiiiiiii.........ll" +
        "lllkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkiiiiiiiiiiiii..........kkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkk" +
        "iiiiiihec88aa..........kkha447559999aaaaagggghhhhiiighiiiihggege8866aeeeeeee........llkgb77333447777" +
        "7777777444444444447ff7749eeeeeeeeeeeee........llka7b7434477777bbbbbbb777777777777bbbb7aeeeeeeeeeeeee" +
        "........lllki774000000000011144444444444447bbbbbaeeeeeeeeeeeee........lllkib740000000111111111111111" +
        "1111147b7geeeeeeeeeeeeee........lllkkbb401111111111111111111111111117b7eeeeeeeeeeeeeee........llllkb" +
        "b40000000000000000010001000111bb7geeeeeeeeeeeeee........llllk9b700000000000001001a000g100111bb7geeee" +
        "eeeeeeeeee........llllk9b70001111101011110ag102g900111bb7ghhhheeeeeeeeee........llllk9b7000111111101" +
        "11109g201g900111bb7ghhhhhhheeeeeee........llllk9b700014orrttttn0001g000g200111bb7ghmmmmmmhhheeee...." +
        "....llllk9b700014orrrtttn0002g000g200111bb7gmmqqsssqmhieee........lkkkk9b700014rrrrtttn1002g000h2001" +
        "11bb7gmqqssssqqmeei..........kkki9b700114rrrrtttn1002g000h200111bb7gmmhgeeeeeeeeh..........lllk9b700" +
        "014rrrrtttn1002g000h200111bb797b99aaggggagee........lllll9b700014rrrrtttn0002g000g500111bb7947bfffff" +
        "ffbgee........kkkkkbb700014ooorrttn0002g000g500111bb7937bffffffbbgee........kkkkkbb70001111111141110" +
        "19000g500111bb7ga7bffffbb9aeee........kkkkkbb70000111111111110111110001111bb7gg37fggg97beeee........" +
        "kkkkibb70001101111111110111111111110bb7gg33feee937eeee........kkkkibb4000ff40111111110111111112540bb" +
        "7gg33feeea37eeee........kkkih774000bf40111111110111111119f70bb7gg33feeea37eeee.....ffhkkkgff74000440" +
        "0011111110111111119f70bb4ag33feeef3788aa.....fgfkkifbb740000000000111100111111100001bb49g33fgggf3422" +
        "22.....ffbgghfbb74000000000000110011110000001bbb77933doood3422225cc...f99999bb7300001111111110000000" +
        "0000001bb777933ddddd345aaaacc..................55555555555552211111117b774433djjjd77ccccc..........." +
        "...........................a545f9999fffffffff........."
  ],
  "scriptorium": [
    0, -19, 63,
    [
      "#3e2318", "#3e2e27", "#463630", "#533b31", "#552f1f", "#5b4c3e", "#683c2c", "#7c3e2b", "#7d6e57", "#834834",
      "#855441", "#868472", "#897034", "#8b5e4b", "#985941", "#9d856a", "#a09984", "#a4984d", "#abaaa0", "#abac3f",
      "#ae7054", "#b89d7f", "#b8a891", "#bdb9b0", "#c28c69", "#c7b195", "#c9c8c3", "#d29c78"
    ],
    "............................kk999d.........................................................kk777a..." +
        "......................................................kk977a........................................" +
        "..................h62m..............................................ff...........jc2...............5" +
        ".............................k9ekkkkf......fhc3...fffff8ddddd643...........................de69eeeee" +
        "eeeeaa999766777799d96669444...........................e74677777777777777666667777da66600442........." +
        "................ae4044444666677777777779999add666004443........................a7dkrrrrrrrrrrrrrrrrr" +
        "rrrrrrrkd6660004432......................aekrrrrrrrrrrrrrrrrrrrrrrrrrrkd7666404443.................." +
        "....eerrrrrrrrrrrroooooooooooooooke9669da44633....................a99eeeeeeeeeeeeeeeeeeeeeeeeeeeaea6" +
        "67da944633..................da7dkkkooooooooooooooooooooookkoea66666644663..................a9ekkkkkk" +
        "kkkkkkkkkkkkkkeeeeeeea9aa666440444663................d96777777777777777777999999eeeeeeed666aa9644466" +
        "3...............a76ekkkkkkkoooooorrrooooooooooooooe9669eaaa94663..............aa9oorrrrrrrrrrrrrrrrr" +
        "rooooooooooooea667aaaaa94663............daaoooooooooookkkkkkkkkkkkkkeeeeeeeeea66666666644663........" +
        "...a9e999999999999999999977777777777777ae66666444404463..........da7777779999999aeeeeeeeeeeekkkkkkkk" +
        "kkke766eeeaa9644663.........a79oooooooooooooooooooooooooooooooooooe966aeeeeaa764663.......da9kkkkkkk" +
        "kkkkkkkkkkkkkkkkkkkkkkkkkeeeeea666997777666463.......a64777777777777777777777777777777777777ed666444" +
        "4444444443....d97007799999999999999999999999999799777776966444444444000435...ddkoooooooooooooooooooo" +
        "ooooooooooooookkkk97777aaaaa999664035..ddddddddddddddddddddddddddddddddddddddddddaaaa666665665555555" +
        "5.daddddddddddaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa66666666665555558dddddddddddddddddaaaaaaaaaaaaaaaaaa" +
        "aaaaaaaaaaa6666666666555555.....pmmmmmmmmmmmmmmllllllllllllllllllllllllllgff8...................nmgm" +
        "mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmgg...................qqngmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmggg" +
        "gg...................qqniippppmmmmmmmllllllmmmmmmmmmmmmmggggggggg...................qqqinppppmmmmlll" +
        "lllllllllllmmmmmpnniiiiiiiig...................qqqnnpmmmlllo8a3118kdfflllllllllmmnnnnnnniig........." +
        "..........qqqnnmlllf831111118d011258fflllllmnnnnnnniig..51001............qqqnmlf521111111118f0111111" +
        "1135llnnnnnnnnniib102112............qqqnml855555555555ff12222222211lmnnnnnnnnnii.558835............q" +
        "qqnmlfgllllllmllllf5bbffbb8888lpnnnnnnnnnii.23f511............qqqnmlf011222222338f11111111111lpnnnnn" +
        "nnnnii.23g511............qqqnmlf112222222228f11222222111lpnnnnnnnnnii.25g511............qqqnmlf12222" +
        "2222228f11222222211lpnnnnnnnnnii.55g511............qqqnmlf122222222228f12222222211lmnnnnnnnnniig55g5" +
        "10............nqqimlf122222222228f12222222221llniiiiiiiiigg55g835............qqnnmlf122222222228f122" +
        "22222221lpnnnnnnnnnnigbbbbbb............qqnnmlf112222222228f11222222221lpnnnnnnnnnnig....bb........." +
        "...qqnnmlf112222233338f12222202221lpnnnnnnnnnnig.....b.............iiimlf112222122228o11222212221lpn" +
        "nnnnnnnnnig.....b.............npnmlf122222122228o22222212221lmmgbbbbbbbbgg.....b.............npnmlf1" +
        "22222123328l22222212221lmgf44044003fg.....b.............npnmlf122222133328l22222212221lmgf44444403fg" +
        ".....b.............npnmlf122222133328l22222212221lmgg44444443fg.....bb............npnmlf011222122228" +
        "l22222213221lmgg44444443fg.....bb............npnmlf012355555538l22222212221lmgg44444443fg..........." +
        "........nppmlf012333333338l22333322221lmgg44444443fg...................nppllf012333333338o2233332222" +
        "1lmgg44444443fg...................nppllf012333333338o42333332221lmgg66444443fg...................ppm" +
        "llf012333333338o42333332211lmgg4a644443fg...................ppmllf001333333338o42333322211lmlg4a9444" +
        "43fg...................ppmllf00124333333do41444444110lmlg46644444ff...................ppmllf11124411" +
        "111ao40111111100lmlg44444444ff...................ppppppppppppppmlllrfffff888daalllg44444404ff......." +
        "............pppppppppppppppppppppppppppppllggf440440048f..................pppmlllllllllllllllllrrrpp" +
        "plllllfff440000008f...8................mmllllllllllllllllllllppplfffgfff4000000088..88.............." +
        ".......................llmm..fffb8b3335555588888.........."
  ],
  "belltower": [
    12, -55, 41,
    [
      "#000000", "#221a16", "#362d28", "#45403f", "#575354", "#5f4634", "#676260", "#77726e", "#7a5b2d", "#8b877e",
      "#9abc76", "#9b968c", "#a36d09", "#a57a33", "#a5a04f", "#ada9a2", "#b8ad91", "#babab5", "#bc8b02", "#c7bca2",
      "#c7d649", "#d3cfb9", "#d5af07", "#d6dad5", "#d9d76c", "#e3f397", "#e9d102", "#ece2cd"
    ],
    "..................rom.....................................lomqm....................................p" +
        "mmqmdfg.................................oiimic...................................kiiiid............." +
        "......................aoccc.....................................lccd................................" +
        ".....lcce...................................hff97979..............................b4322222222227...." +
        "......................lh7444444333214..........................nhb7766644443333....................." +
        "...nlf977666644443334.......................nhb9776666444443327.....................nhf9776666644444" +
        "3333....................nnhb977666666444443334..................nnhf97776666664444433336............" +
        ".....nnhb97776666666444443333................nnhfb977766666664444443333..............nnhfb9777766666" +
        "6644444433334.............nnhfb977777666666664444433337...........nnhfbb997777766666666444444333...." +
        "......nnhhffb9997777777666666644444434........nhfb977666664444444444444444443333.......h733222222222" +
        "2233333333333333333224.....lh6333222222222333333333333333332224.....hf733333333332233333333334443333" +
        "3224.......752110011111115555111110000012233.........552110111111188c521111100112587..........552110" +
        "11111118dd52221110011258...........55211011111118dd52221110011258...........55211111112118dd52222110" +
        "011258...........55211111122228dd52222210011258...........55211111121118dd52212210012258...........5" +
        "5211111122228dd53222210012255...........55211111122228dd53322210012255...........55211111122228dd533" +
        "22210012255...........55211111122218dd53322210012255...........55211011122218dd53322210012255......." +
        "....55211011122218dd53322210012258...........552110111222188d53322210012258...........55211011111115" +
        "8852222210012258...........321100011111125532222110011225..........lfb97766666666666666444444444466." +
        ".......hhfb977664444466666666666644444444........hf.977666444666666666666664444444........h...674666" +
        "66667467777766666666446............393gggggggj52jjjjjggggb7.................3b34gggggjj52jjjjjjjggb7" +
        ".................3b327gggjjj52llllljjjgg7.................3b7b27ggjjj42lllllljjgg7.................3" +
        "99jb39gjjj42lllllljjgg6.................39fjj959jjj42lllllljjgg6.................27ljjj95bjj42llllll" +
        "jjgg6.................27rjjjj95bj42lllllljjgg4.................29rjjgjj73932lllllljjgg4............." +
        "....2frjjjjjj6322lllllljjgg4.................1hrjjjjjjj322lllllljjgg4.................7lljgjjjll922j" +
        "lllljjgg97................b9b9666666762367777764343.................2jg977666643462jljgg9344........" +
        ".........1ljggggggjj32hh9lljj63g6.................2rjggggjjjj31lrbbljb3bg6.................2rjggggjj" +
        "jj31nrr7fg47jg7................43rjggggjjjj32rrrl464gjg7................43rjggggjjjj32rrrr93bjjg7..." +
        ".............34rjggggjjjj32lrrl43gjjg7................36rjggggjjjj32lrr7696jgg7................37rjg" +
        "gggjjjj32lrb4lj69gg7................39rjgggggjjj32jj3lljg4bg7................3brjgggggjjj32g4jrrlg74" +
        "g7................3frjgbgggjjj3269rrrljb367................hlljfbbfffjf323rrrlljb6144..............h" +
        "fb99777999bb646ffbb9764443..............hb97766666667777777776644336..........hhhhf97666446666677777" +
        "666443336.6.......hfhhhhhffb9977777777777666664444444......hfb97664444466666666666666444444444......" +
        "..b99644444444444466666666644444444.........blb77666666676777777777777779b...........bnh997777799999" +
        "9b999bbbbb9999b...........fnhb999999b9bbbbbbbffffffbbb9b...........hnhb99999bbbbbbfffffffffffbbbb..." +
        "........hnhb99999bbbbbbffffffffffbb99b...........lffb999bbb99bbbbbfffffhffb9799...........lb9b999bbb" +
        "4666676fhhhfff764699...........hb79999bbb5555554fhhhfff444499...........hb9bbbbbbb557f554fffffff4444" +
        "79...........bb9bbbbbbb5555554fhhhhff444479...........hbbbbbbbbb5555554fhhhfff664679..........nnfbbb" +
        "bbbbb5555554fhfffffbb99999.........rnffbbbbbbb5555554ffffffbbbb9999.........rlffbbbbbbb5555554ffffff" +
        "bfbb9997.........rlffbbbbbbb5555554ffffffffbb99979........rnfbbbbbbbb5555555bfffffbbbb99977.......nr" +
        "lfbbbbbbbb5555555bffffffbbb997777......nnlfb99999b935555559bbbbbbbb997666466.nlhrnhf9999999935555359" +
        "9bbbbbb99776444667n..fhhhhhh....9677766699bb999977776444444...99997b77777777777777777776666444433344" +
        ".........7..77766666666677666666666666777"
  ]
};
