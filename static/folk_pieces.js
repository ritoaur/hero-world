"use strict";
/* The buildings of the other peoples: every column of lowpoly/tries.png is one people. Made by pieces.py folk */
const FOLK2 = {
  "ibis": {
    "brickhouse": [
      -1, -15, 66,
      [
        "#1e4139", "#28574c", "#2a170b", "#397d6c", "#3c8372", "#3f2616", "#3f8a78", "#4f321e", "#735d46",
        "#764621", "#7d8e86", "#8a5a2f", "#947f5a", "#9d6837", "#a4ab8c", "#a7976f", "#a87845", "#b78950",
        "#b8b8a8", "#b99763", "#bac1c7", "#c5a776", "#d1b78a", "#d8c198", "#ddd1c4"
      ],
      "....................................nnnmllj......innmljjf..........................................." +
          "..nnnmjjjeeeeeeinnmffff.............................................nmmmjjjeeeeeeinnmffff..........." +
          "...................................lljghjjjjjjjllljhjff............................................." +
          ".mmmhhhhhhhhhhlmmfff...............................................mmmhhhhhhhhhhfmmfff.............." +
          ".................................nmmhhhhhhhhhhlmmfff...............................................m" +
          "mmjhhdbbbfjjlmmjff...............................................mmmfff8999ieemmmfff................" +
          "...............................jjjhgcdbb8iillljhhgg.............................................jhhh" +
          "hhhdbb8imljhhhggg.............................................jjhhhhhbbbbemjhhhhggg................." +
          ".............................lllhhhhhhhhhhllljjjf..............................................mmmjh" +
          "hhhhhhhhlmmhhhh..............................................mmmhghhhhhhgglmmhhhh.........nnnnnnnnnn" +
          "nnnnnnnnnnnnnnnnnnnnnnnnnnnnnnmmmmmmmmmmmnnmljjjffffffj.nnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnn" +
          "nnnnnnnnnnljjjjjfjjjjfnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnljjjjjjjjjjfnnnnnnnnnnnn" +
          "nnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnljjjjjjjjjjfnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnn" +
          "nnnnnnnnljjjjjjjjjjfnnnnnnnnnnnnnnnnnnnnnnnnnmmmmmmmmmmmmmmmmmmmmmmmnnnnnmljjjjhhhhhhfgggggggggggggg" +
          "ggggggggggggggggggggggggggggggggggggggggggbbbbbbbbb8gggggggggggggggggggggggggggggggggggggggggggggggg" +
          "ggggggggbbbbbbbbb8...llljjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjcccccfff......lllhdddhjjjjj" +
          "gdddhjjjjjgggdhjjjjhdddgjjjjjjgdddhjjjjf9999cff......mllhgddhjjlljgddbgjjjjjddddgjjjjgdddbjjjjjjgbbb" +
          "gjjjff99b9cff......mmlhggdhjllllgddbgjllljddddgjjllgddddjjjlllgddbgjjlff99bbcf.......mmmjhhhhlllllgg" +
          "gdgjllljddddgjlllhddddjjllllhdddgjllff99bbff.......mmmmlllllllllljjjjlllllhghhhjllljggggjllllljggghl" +
          "lmlfffffff.......lljjjjjjjjjjjjjhhjjjjjjjhhhhjjjjjjjjjjjlllljjjjjllljfffcfff.......lhhhggggggggggggg" +
          "ggggggggdddddggggggggggggghhhhhhhhhdbbbbbb.......nmmmmlllllljjjjjjjeaaaiimeaaaalllfcccchhhhhhhhhhhhh" +
          "hgggccccf......nnnnmmmmmmmmmmmmml4666kooi3336ooo43331lllllllllmmmllfffffff.......mmmmllmmnnnnnnlljja" +
          "666kook3366ooo43631fjjlmmmmmmmmmljcfgcccc......nmmmmmfcccefccfmmm4666kook3366ooo46631lllmmmmmmmmmllf" +
          "ffffff.......nnnnnnc222c8228mmm4666kook6666ooo46631emmm7775e8758ffffffff.......nnnnnnc522c8228mmmi44" +
          "6ioii3333iii46631mmmm5522e7558ffffffff.......nnnnnnc52288558mmmmnmjjjl825222222ceeemmmn5522e7558ffff" +
          "ffff.......nnnnnnc52255528mmmnnmjjlf5555552555lllmmnn5522c7558ffffffff.......nnnnnnc52288528mmnnnljj" +
          "l955555555558lmmmnn552222558ffffffff.......nnnnnnc522c8228mmnnmjjjf555577575557lmmnnn5522f7558ffffff" +
          "ff.......nnnnnnc52288228mnnnljjl8575777577555cmmnnn5522c7558ffffffff.......nnnnnnc77588558nnnnljjl75" +
          "557775777578mnnnn5522c7558lfffffff.......nnnnnnnnnnnnnnnnnnnljjl57557775777577nnnnncc88fc88clfffffff" +
          ".......nnnnnnnnnnnnnnnnnnnjjjf57557775777577nnnnnnnnnnnnnnnlffffff.......hhhhhhhhhhhhhhhhhhhjjjf5755" +
          "7775777577lllllllmmmmmmmmjhgdbbb.......mlllllllllllljjjjjjjjjf57557775777579hhgghhhhhhhhhhgdbbbdcc.." +
          ".....nmmmmmmmmmmmmmmmmmmljjf57557775777577lllllllllllllljfffffff.......nnmmmmmmmmmmmmmmmmmljjf575577" +
          "75777577mmmmmmmmmmmmmmlffffcff.......nnnnmmmmmmmmmmmmmmmljjf57557775777577mmmmmmljmmmmmnlfffc99f...." +
          "...nnnnnmmmmmmmmmmmmmmljjf57557775777577mmmmmmlhmmmnnnlfffc99f.......nnmnnnmmmmmmmmmmmmmljjf57557775" +
          "707577nmmmmmljmmnnnnlfffc99f.......nmjnnnmmmmmmmmmmmmmljjf57557775707577nmmmmmmmmmmnnnlfffc99f......" +
          ".nmlnnnhgdmmmlllmmmmljjf57557775707577nmmmmmmmmmnnnnlfffcb8f.......nnmnmmgbbmllllllllmljjf5755777577" +
          "7577nmmmmmmmmmmnnnlfffffff.......nnnmhhdb9lllllllllljjjf55557775777577mmmmmmmmmmmnnnlfffffff.......n" +
          "nnlgddb9lllllllllljhjf55557775777577mmmmmmmmmmmmnnlfffffff.......nnnlgddb9ljjjjjhhjljhjf555577757775" +
          "77mmmmmmmmmmmmmnlffffffff......llllljdb9jjmmmhgddgghhc25555775777577lllllmmmmmmmmnlffffcccc.....ggdd" +
          "ddddb9b9lmmggb99dhhc25555575577577hhgdbbbbddggghgbb997777.....ggddddbdb999lmlggghjhggc2552555557755g" +
          "ggd97999bbddddd99977777.....gddddbbdb999lmlgghbddggc2222555555525ddb9779799bbdddb99977777..........d" +
          "ddb999jlldgb99bccc5555777777755bb977bbb999bbddb99777798..."
    ],
    "pottery": [
      -3, 3, 69,
      [
        "#1f1411", "#441e1c", "#573324", "#602317", "#665440", "#703b28", "#766852",
        "#804e33", "#986448", "#9e5a29", "#a37151", "#ad7836", "#af9469", "#bbb296",
        "#bfa682", "#ccc0a9", "#d58f1b", "#fb9627", "#fcba20", "#fdd03d", "#fee778"
      ],
      "888888888888888888888888888888888888.................................7777777777777777777777777777777" +
          "76686.................................ffffbbbbffffbbbbfffdbbbbffffbbbbffff.........................." +
          ".......ffffbbbbffffbbbbfffdbbbbffffbbbbffff.................................ffffbbbbffffbbbbfffdbbbb" +
          "ffffbbbbffff.................................ffffbbbbffffbbbbfffdbbbbffffbbbbffff..................." +
          "..............dfffbbbbfffdbbbbfffdbbbbffffbbbbdfff.................................dfffbbbbfb99bbbbf" +
          "ffebbbbddaabbbbdfff..................................dddbbbbfb99bbbbdddebbbbde999bbbdddd............" +
          ".......................cecbbefb99cbbceeeecbbc..999bb..cee...................................752..edb" +
          "99e.ceeeeeeee...99acc..225...................................752..eeecce.ceeeeeeee...eeec...225....." +
          "..............................752..aaaaac.ceeeeeeee..888888..255...................................7" +
          "72..898bba.eedddddde..799997..257...................................772..7998ba.eedddddde..899997..2" +
          "57...................................772..8999ba.eeeedddee..799999..277............................." +
          "......772...7999a.ceeeeeeee..799999..277...................................772222799992ccccccccc7259" +
          "999522577.............7555556...............775312579973aaaaacccc7225777552577............375777577." +
          ".............772............................577............377772777..............775..............." +
          ".............577............335555557..............775............................577............335" +
          "555557..............775............................577............233333322..............775........" +
          "....................577............233255555..............775............................577........" +
          "...7778888aa88.............775............................577..........55557777777775...........775." +
          "...........................577.........557788888888888a..........775............................577." +
          "......77778888aaaaaaaaaaa.........775............................577.......111328888aaaa7775554....." +
          "...775............................577.....779888888aaaaaaaaaaaaaa.......775........................." +
          "...577.....5778888888aaaaaaaaaaaaaa......775............................577....5577788888888888888aa" +
          "aaaa......775............................577....5577787222222555555aaaaaaa.....575.................." +
          "..........577...555777752233333333328aaaaaa.....575............................577...555777752233333" +
          "333328aaaaaaa....575............................577...3557775522333333333288aaaaa8....575..........." +
          ".................277..53557775222555553333278888888a...575............................277..235557552" +
          "229999999532788888888...575............................277..33555555222hhhhhhhg32788888888...575...." +
          "........................275..33555555323hhhhhhhg12788888888...575............................255.233" +
          "355555322hhhhhhhg125888888888..572............................255.233355553322hhkjihhg125888888888.." +
          "552............................255.333555553325hhjiiiih127888888888..552............................" +
          "255.133555533355hhiiiiii177788888888..252............................3554113335333325gggggggg0257888" +
          "77787"
    ],
    "tablethouse": [
      -5, -13, 73,
      [
        "#3e362b", "#4c4034", "#584b3d", "#695d4e", "#7a6e5e", "#887c6c", "#938774", "#9a947e", "#a9a388",
        "#abb097", "#bbaf97", "#c3baa3", "#c6b17d", "#c8a940", "#caae59", "#cdc4ad", "#d2cab7", "#dcc878",
        "#dcd2bc", "#ddc34a", "#dfd9c7", "#e6d15b", "#e9e3cf", "#ebdfa5", "#eddd70", "#eeebdb", "#f6f3e7"
      ],
      ".................................77777777..........................................................." +
          "...kqqmkkkkkkkqp.........................................................qqqqppppppppppppppmp......." +
          "..............................................pmmmkkkknologiiiikkk.................................." +
          "...............qqqqqpppppqmlooloppppppppppq.........................................qqqpqqqqqqqqqqpo" +
          "ollljmppppppppppmpp......................................pmmkkkkiiiiiiinllllljhffgggiiiiiiikk......." +
          "..........................qqqqppppppppppppppmllllljhkmmppppppppppppppp..........................ppmq" +
          "qppppppppppppppppphjljjdfkmpppppppppppppppp.........................mmmkkkkkkkiiiiiiiiiiiiifedddcbff" +
          "giiiiiiiiiiiiiiiiii..................pqqqpppppppppppppppppppppppmmiikmmmpppppppppppppppppppppqqq...." +
          "..........qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqm..........mmmmmmmkkkkkkkkkkkkk" +
          "kkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkk.......mmmmmmkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkk" +
          "kkkkkkkkkkkkkkkkkkk.......ppmmmmkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkk.......p" +
          "pmmmmkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkk..........a888888.........8888888.." +
          "............8888888.........8888888............mmmkiiggf.......kkkiggggg............kkkiigggg......." +
          "kkkkiiggg...........ppmmkkiig......fpmmkkiiig..aaaaaaaaa.mpmmkiiii.......mppmkkiig...........mmkiggg" +
          "gb1111113pmkiggggg222222222224pmkiggggg3011100kmkiggggg............kkfggf8000000000akfggb71000000001" +
          "0001aibggf70000000006ifigfg.............mmgiif8111111000bpfiif711111111111110fpfkif70000000008mgkigg" +
          ".............ppgkif9111111100gqgiif811111111111110ipgkig7000000000bpgkkgi.............ppgkif91110000" +
          "00gqgkif811111111111000kqgkig8000000000bpgkkgi.............ppgkifa111110000iqgkif811111111111110kqgk" +
          "kg8000000000gpikkgg.............mpgkifb111111000kqgiif911111111111110mqgkkg8000000000gpikkgg........" +
          ".....mpgkifb444333333kqgiifa11111111111111mqgkkg9011112333kpikkgg.............mpgkiff664444433mqgiif" +
          "a22222222222222mpgkkg9111123447mpgkkgi.............ppgkiff662211110kqgiifa11111111111110mpgkkg900000" +
          "1127ppgkkgi.............ppgiiff763332222mpgiifb23333333333222mpgkkga111122337ppgkkgi.............ppg" +
          "iiffa87655554ppgiiff55555555555555ppgkkgb33444566appgkkgi.............ppgiiff543322222mpgiifb2222222" +
          "2222222mpgkkgb111112235ppgkkgi.............ppgiiff311111110pqgiifb22222212221112mpgkkgb111111112ppgk" +
          "kgi.............mpgiiff311111111pqgiifb22222222221222ppgkkgb111111113ppgkkgi.............mpgiiff3111" +
          "11111ppgiifb11111111110001mpgikgb111111113ppgkkgi.............ppgiiff311111111ppgiiff44444444444444p" +
          "pgikgb111111113ppgkkgi.............ppgiiff321111111ppgiiff55444444445555ppgikgf111111113ppgkkgi....." +
          "........ppgiiff311111111ppgiiff11111111111112ppgikgf000111113ppgkkgi.............ppgiiff544444434ppg" +
          "iiff33333333333334ppgiigg333444446ppgkkgi.............ppgiiff766666545ppgiifg77666666666667ppgiigg55" +
          "5566779ppgkkgi.............ppgiiff643333222ppgiifg33333321333333pmgiigg211123314ppgkkgg............." +
          "ppgiiff654433333pmgiifg33333332444434pmgiigg323334414ppgkkgg.............ppgiiff755444334pmgiifg4333" +
          "3332444444pmgiigg333345515pmgkkgg.............ppgiiff422222112ppgiifg21111111111112pmgiigg100011127p" +
          "mgkigg.............ppgiiff422222213ppgiigg22211111111113pmgiigg100111227mmgkigg.............ppgiiff4" +
          "22222212ppgiigg22211111111112pmgiigg111111227mmgiigg.............ppgiiff422222223pmgiigg222111111111" +
          "12pmgiigg111111227mmgiigg.............ppiiiff533322223pmgiiff22222222222213mmgiigg111122337mmgiigg.." +
          "...........ppiigff877766544pmgigff66665554444444mmgigff223578888mmgigfg............mppkiigfb7644435f" +
          "mmiiigfa654443333335ammiiigg83344558bmmiiggi............mmmkiiifb4322217mmkkiggfb422221100006mmkkigg" +
          "gf4111227gkkiiggff........mmmmmmmkiiiiiiiigimmmkkiiiiifffffffbbbbimmkkiiiiiiffgggiikkkiiggggg......m" +
          "mmmmmmkkkkkkkkmmkmmkiiiiiiiiiiiiiiiiiikkkkiiiiiiiiiiiiiiiiiggfffff......mmmmmmmkikkkkkkkkkmmkiiiiiii" +
          "iiiiiiiiiikkkiiiiiiiiiiiiiiiiiiigffffff......mmmmmmmkiiiiiiikkkkkiiiiiiiiiiiiiiiiiiiiiiggggfffffffff" +
          "fffiiffbbbbb...mmmmmmmppppppmmmmmmmmmmmmmmkkkkkmmmmmmmmmmmkkkkkkkikmpppppppppppmmkkkkkkgkgggfbaiiigg" +
          "iiggfgiiiiigfffffggiiggggggggggbbbbbbbbbfkgiiifikggggigbaabffkggfffbiiiffiiggfffgiiiggfffffgiigggggg" +
          "ggggbbbbbbbbafkggggffigggggfa88abfkggffffiiibagiggfabfgggffffffffgiggggggggggbaaaaaaa8bkggggbbgggggg" +
          "ba66abb..9999bffb87ffffb88abbfbbbbbaaabggggfffffff88a8888868kggggaagggggfa85589....................." +
          ".........................867........................."
    ],
    "heraldstone": [
      2, -16, 58,
      [
        "#357566", "#367667", "#3f8a78", "#5d513a", "#684928", "#7a5c33", "#7d795c", "#8f5f2a", "#927142",
        "#94956e", "#9cad90", "#a98f60", "#ac6034", "#ae8043", "#b0a179", "#b6ae8d", "#be9853", "#c0aa6f",
        "#c1b086", "#c5b999", "#d0c29e", "#d3b555", "#d8cbae", "#dfbf7f", "#e7d1a1", "#ede4cd", "#f5f2dc"
      ],
      "................................kkkmmmmmmmmmm.............................................jjjjjjjjjk" +
          "kmmm..........................................mmkjjjjjjjjjkkkkkmm..................................." +
          "....jjjjjjjjjjjjjjjjkkk.......................................jjjjjjjjjjjjjjjjkkk..................." +
          "...................kjjjjjjkokjjjjjjjkmm...................................mppmjjjjjinnnijjjjjjkkjjj." +
          "................................mmmkjjjjjihhnnkkjjjjkkfff.................................mmmkjjjjji" +
          "hhnnkkjjjjkkfff.................................mmmkjjihhhhhoonhfjjjkkfff..........................." +
          "......mmmkjjibhhhhhhhbijjjkkfff.................................mmmjjjjehhhhhhgejjjjkkeef..........." +
          "......................mmmjjjjfehhhhdbijjjjkkeef.................................mmmjjjjjiehhbbefjjjj" +
          "kkeff.................................mmmjjjjjiehheeefjjjjkkfff.................................mmmi" +
          "jjjjiihheeijjjkjkkfff.................................mmmijjjjiiiiiiijjjkjkkfff....................." +
          "............mmmeiiiiieeiiiiiiiiikkfff.................................mmkfebdbb85febbd8eb5kjfff....." +
          "............................mmkfeb8bb85iebbd8eb5jjeee.................................mmkfebbeebbiie" +
          "ebbie9kjeee.................................mmkfeijjjjijjjjijjjjkjeee..............................." +
          "..mmkfeijjjjjjjjjijjjjkjeee.................................mmkieb8be858ib85ee88kjeee..............." +
          "..................mmkied88e855hb55eb85jjeee.................................mmkfeiijjjjjjjjjjjjfjjee" +
          "e.................................mmkieijjjjjjjjjjjjjfjjeee.................................mmkfeeei" +
          "ieeiieeeiieejj9ef.................................mkkfe88eb55bb855be75jjbef........................." +
          "........mkkfe88bb55bb855be75jjbef.................................mkkfeijjjjjjjjjjjjiijjfff........." +
          "........................mkkiejjjkkkkkkkkkkkjjjfff.................................mkkieijjjjjjjjkkkk" +
          "kjjjfff.................................mmkfed88h855ee8bi844ejfff...................36bbbbbeb96...mm" +
          "kihbbbhb88eebbh854ejfef...................35222222d55...mmkihjkkkkkkkkkkkkkjjjeef..................." +
          "33111111143...mmkihjkkkkkkkkkkkkkjkkeef...................33111d11143...mmkiheejiiiijiiijiiikkfff..." +
          "................33111ll2244...mmkihd8ib54bh855eb54kkfff...................3311gllg244...mmmihd8hh85b" +
          "h885eb54jkfff...................331dlllld44...mmmihjkkkkkkkkkkkkkjkkfff...................331llllll4" +
          "4...mmmihjkkkkkkkkkkkkkjkkfff...................337gllllg44...mmmihhiiiiijjjjjkjiikkfff............." +
          "......33701dd1244...mmmihddhg44bg777eb77jkfff...................33711122254...mmmihddgg44dg777eg75kk" +
          "fff...................33122222254...mmmihkkkkkkkkkkkkkjikkfff...................35122222275...mmmihk" +
          "kkkmmmmmkmkkkkkkfff...................33122222275...mmmihiijjijjkkkkkkkkkkfff....................6.." +
          "..........mmoihdchg77ddnggigd8kkfff.................................mmoihd8hg77ddhgghgd8kkfff......." +
          "..........................mmoihnkoooooonhhnihgkkfff.................................moonhnkoooooonnn" +
          "oonhkmijf.................................ooonlhhnnnkoonnnoonnmmimi................................." +
          "ooongcc7nd78l778nd77kmiii.................................ooongcccld78l778hd77kmiii................." +
          "................ooonnooooooooooooooononii.................................oonnnnnooooooooooooononii." +
          "................................nnnllllnnnnnnnnnnnnngonhg...........mpmmmppppppppppppppppppqqqpppppp" +
          "ppppppppppppppqqqppmmm....ppmjjjjjjjjjjjjjjjjkkkjkkkkkkkkkkkkkkkkkkmmmmmmkfjjjjj....mmmjjjjjjjjjjjjj" +
          "jjjkkkjkkkkkkkkkkkkkkkkkkmmmmmmkfjjjjf.....fjjjjjjjjjjjjjjjjjjkjjkkkkkkkkkkkkokkkkkkmmmmmkfjjjjeaaaa" +
          "aaafffffffeefffffffiiiijjjkkkkkkjkknkjjkkkmmmmmkfjfff.......................................b8b....." +
          "............"
    ]
  },
  "cat": {
    "brickhouse": [
      -2, -15, 68,
      [
        "#000000", "#391807", "#49505f", "#4d2610", "#5c371f", "#666e60", "#69442b", "#795738",
        "#868a8c", "#8b7754", "#8e6341", "#94661b", "#9c6e4b", "#a18e60", "#a29d73", "#a67f58",
        "#aa751f", "#b08b64", "#b4b1a4", "#b88750", "#ba8022", "#bd9d78", "#c78924", "#c7ae8c",
        "#c89564", "#d1ac85", "#d49327", "#d5b996", "#d7cdc0", "#d99628", "#e0cfab"
      ],
      ".....................................nrrrrrrrrrrrrrrrnlleee........................................." +
          ".....nnnnnnppppnpnnpplddddd..............................................nnppppppppppppllhdddd......" +
          "..........................................hjjjjjjjjjjjjjjjffff......................................" +
          "..........oooooooohhhhhhhdffff................................................lllllllllllooohhdddd.." +
          "..............................................llllllllllllllhhdddd.................................." +
          "..............llllllla77ellllhdddd................................................lojojjc431eoojjjjj" +
          "d..................................................ojjhjf431loojjjjjd..............................." +
          "...................looohj431loojjjffd..................................................lloooj633looj" +
          "jjccff...............................................lpoooooooooooooojjjcc.........................." +
          ".....................pooooooooooooooojjccc...............................................loooooooooo" +
          "oojjjjcaaa..............uuuuuuuuuuuuuurrrrrrrrrrrrrrrrrrrppppppooppppplppllpppllhhddd...rrrrrrrrrrrr" +
          "rrrrrrrrrrrpppppppppppppppppppppoppppppppppppphddddddln.rrrrrrrrrrrrrrrrrrrrrrrppppppppppppppppppppo" +
          "cpppppppppppppldddddddddrrrrrrrrrrrrrrrrrrrrrrrppppppppppppppppppppojpppppppppppppldddddddddrrrrrrrr" +
          "rrrrrrrrrrrrrrrppppppppppppppppppppprpppppppppppppldddddddddrrrrrrrppprrrprppppppppppppppppppppppppp" +
          "ppppplppppppllllllhddddddddd..hhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhfffffffffffff99999999....hh" +
          "hhhhhhhhhhhhhhhhhhhhhfffffffffffffffffffffffffffffffff99999999....lhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh" +
          "hhhhhhhhhddhffddddddddff9ffddd......lfffcfhlllllhffffhhhcccchhhhhhhhhccccfhhhhhccccdhhd99999dd99...." +
          "....lfccaalllllllccccllhcccahllllllllcccadlllllcccchllh999a9ed99........pfccccffhlnnlccccllhcccahlll" +
          "lllllcccafhllllccccellh999a9ed99........nhffhhhhhhhhhhhfcffffffcfhhhhhhhhhfffccfffffffffffff99a9e9a9" +
          "........lhhhnnnnnnnnnnnnnnnlhhhllnnnnllllllllffhhlllllllllhff9a7d9a9........llhhlnnnnnnnnnnnnnnlhhhl" +
          "lllllllllllllhfhlllnnnnnlleff9aad999........rlhhlnrrrrrrrnnlfffhhfffffffffffffffccffllnnnnnnnnldf9a9" +
          "ede.........rrlhlnrrrrrrrrnhffffcaaaaaaaaaaaaccccccflnnnnnnnnnnlhf9eede.........rrphnrrrrrrrrrrlfngg" +
          "ggiir8gggg8ee85555rllnnnnnnnnnnnhd9eede.........rrphnrrrrrrrrrrnfiqtttsssmttttsssibkkmsnlnnnnnnnnnnn" +
          "ld9eede.........rrphnrrrrrrrrrrnfiqtttsssmttttsssibkqmsnnnnnnnnnnnnnld9eede.........rrphnr644474666l" +
          "fiqtttsssmttttsssibkqmsnnna666a6777elh9eede.........rrphnr664473666lfnmmm8issmqqqqissi2gmmslnn764474" +
          "666elh9eede.........rrpfnr666473666lflrrhfnnn9522247acaflnhfnn764474666elh9eede.........rrpfnr666473" +
          "666lhlnrhfllc764333367achnhfln764473666elh9eede.........rrpfnr666473666lhlnrlflfa644333334a7flhfln76" +
          "4473466elh9eede.........rrpfnr664473666lhlrrlfhf74443333317aadhfln744473466elh9eeee.........rrphnr66" +
          "4473466lhlrrlhha44443333304aacffln744473444elh9eeee.........rrphnr644473444lhlrrlhf6644433333137aaff" +
          "ln744463444elh9eeee.........rrphnrrrrrrnnnnphprrlha6644433333134cafflnllhhlhhhdnll9eeee.........rrph" +
          "nrrrrrrrrrrphprrofa6644433333033accflnnnnnnnnnnnpl9eeee.........rrphnrrrrrrrrrrphprphac6644333133033" +
          "6ccflnnnnnnnnnnnpl9eeee.........rrlhnrrrrrrrrrnphprlfaf66443331330334fcflnnnnnnnnnnnpl9eeee........." +
          "rrlhnrrrrrrrrnnphprlcah66443331330334fcflnnnnnnnnnnnpl9eeee.........rrlhnrrrrrrrrnlloprlaah664433311" +
          "30344fcflnnnnnnnnnnnpl9eeee.........rrlhnrrrrrrrrpllhprhacl67443331130464fcflnnnnnnnnnnnpl9eeeee...." +
          "....rrlhnrrrrrrrrnlloprhacl6h643331130463ccflnnnnnnnnnnnpl9eeeee........rrohnrrrrrrrrrrrrrphacl7h743" +
          "331130331cfflnnnnnnnnnnnpl9eeeee........rrhhnrrrrrrrrrrrrrpfaco77443331130114ffflnnnnnnnnnnnpl9eeeee" +
          "........rrhhnnrrrrrrrrrrrrpfaco76443331130111afflnnnnnnnnnnnpp9eeeee........rrhhlllrrrrrrrrrrrpfaah7" +
          "6443331130111afflnnnnnnnnnnnpp9eeeee........rrfhhoonrrrrnppprrpfaah76443331130111affllnnnnnnnnnnpp9d" +
          "edee........rpfhhohnrrrnllooppphaah76443331110111affllnnnnnnnnnnpp9dddde........rpffoollppppoojjopph" +
          "aah66443311110111afchlnnnnnnnnnppp9dddd99.......lhacfhhhhhhhhjjfhhof64h66443311110111ffcfhllllllllpp" +
          "pp9999aaa.......hf67ccccccccccccccff41h66443311110111fc6acccccccccccff799aaaa.......hf66accccccccccc" +
          "ccff41h66443311110111fc6aaacccccccccff7997777.......hf66acccccccccccccff41h66433311110111fc47aaaaaaa" +
          "aaaaff79a7777.......hf66acccccccccccccff43h64443333443334fc47aaaaaaaaaaaff7997775..."
    ],
    "pottery": [
      -4, 4, 71,
      [
        "#2d1d11", "#446b42", "#462818", "#5c4b38", "#5d3525", "#627d57", "#74644e", "#764a33",
        "#885739", "#938769", "#947253", "#9b6647", "#9b813a", "#a1b08f", "#aba17b", "#af7d5a",
        "#b09663", "#b2501f", "#ba612f", "#c17b48", "#c1af7b", "#c2b993", "#ccc9a5"
      ],
      ".66777777777777777777777777777778869...................................mmmmliiiilllliiiilllljiiiekkk" +
          "iiiieell..................................mmllliiiilllliiiillllihhhlllliiihkkk......................" +
          ".............mmllliiiikllliiihllllihhhlllliihhkkk...................................mmllliiijllllgih" +
          "hllllihhhlllljjhhkkk...................................mmllkhiikkkkkkjhhllllihhhklllllihgkk........." +
          "...........................lllkhhhjhhhhhhhhllllihhhjhhhhhhhgkk.....................................e" +
          "ggciiihhhhhhhikgggjiiijhhhhhhhfgggg....................................742ggghhhhiggg...eegggghhhhh9" +
          "96447.....................................872..kiiiii......dd...kihhhi...444........................" +
          ".............872..llllllllllllllllllmmlll...443.....................................b72..fhhhhha9.ee" +
          "eeeeeggbbbbb...444.....................................b82d.gihhhhl....llll..lhhhhh...444..........." +
          "..........................b82..kjihhhg..eeeeeeeekihhhh...444.....................................b82" +
          "..kjihhhgllllllllllljhhhh...444.....................................b82..kjhhhhfllllllll...jhhhhb..4" +
          "44....................................ab82..egffffgee9eeeeeeeefffff9.9444..........................." +
          ".........ab82...........................9444..............a9a66.................ab72................" +
          "............444..............88843.................ab72............................444............bb" +
          "8888783...............ab72............................444............788877744...............ab72..." +
          ".........................444...........afffgffffaa..............ab72............................444." +
          ".........bbbbbb8888877.............ab72............................444.........abbfffbfffab87a......" +
          "......ab72............................744.........ffffffffffffabba...........ab72..................." +
          ".........774........fffffffffffffaaba...........ab72............................774.......bfffffffff" +
          "fffffaabb..........ab72............................774......abffffffgfffffffaabba.........ab72......" +
          ".....................6774......bfffffffffffffffaabbba........ab72...........................6774...." +
          ".bbfffffffffffaaaababbb86.......ab72...........................6774....8bbfffbbbbbbb88888888bb88...." +
          "...ab72...........................6874....8bffffb8788777773778bb8888......ab72......................" +
          ".....6874...88bfffff87bbbb8873788888887......ab72...........................6874...bbbfffffb7fffffa8" +
          "77788888776.....ab72...........................6874..78bbfffffb7gkgggga8747778778a.....ab705........" +
          "..................6874..78bbffffab7gkgggga874477777783....ab705..........................6874..788bb" +
          "fffbb7gkkggga874447777743....ab705..........................6874..3788bbbbb87gkkggga87224444444....." +
          "ab405...........................872.7778888888b7gkkggga870022244447....ab405........................" +
          "...872.48bffffffb7496gggga8744777777773...a8405...........................872647bbfffffb739aggggb874" +
          "47777777436..a8405...........................8729378bbbbbbb87ggggggb83444777744443..a8405..........." +
          "................87296478bbbbb887ggggggb83224444444323..88401..........................68726644788888" +
          "877fgffff874000000000332"
    ],
    "tablethouse": [
      -5, -13, 74,
      [
        "#372c25", "#473b31", "#534639", "#605143", "#6c5d4d", "#7a5f47", "#7c6b5a", "#857564", "#937f69", "#957925",
        "#9e8c75", "#a38a31", "#a89d86", "#adac94", "#b8a07f", "#b9b097", "#bba555", "#beb9a3", "#c6af89", "#c8ad6d",
        "#ccc6b3", "#d1bea0", "#d6cfbe", "#dac37e", "#deccb0", "#e0d7c4", "#e5dfd0", "#ede9dc", "#f7f5ed"
      ],
      "....................................dd.............................................................." +
          ".....sssrrqpqqqp...............................................................ssrrrqqqppmk........." +
          "..................................................dddponjggggggnfddd................................" +
          "...................sssssrrrrrgbb99999mqqqqrrrrq.........................................ssssssssssss" +
          "sssnnnjjjjgrrrrrrrrrqqqqq.....................................srrqqppoooolllnnnnnnnnjjjjjjjjiiiiiihh" +
          ".............................sssssssssssssssssssrrronnnnnnjpppqqpppppppppqqqqqppm..................." +
          "..ssssssssssssssssssssssspnnnnnnnqrrrrrrrrrrrqqqqqqqqpp.....................ppppppooooooooooooolllln" +
          "nnnnnnjjjiiiiiiiiiiiiiieeeeei..................sssssssssssssssssrrrrrrrrrqnnnnnnoppqqqqqqqqppppppppq" +
          "qqqqqqq..........rrrrssssssssssssrrrrrrrrrrrrrrronnnnnomqqqqqqqqqqqpqpqqqqqqqqqqqmpm.......rrrrrrrrr" +
          "rrrrqqqqqqqqppppppmmmmponnolfhkkmmmkkkkkkkkkkkkkkkkkkkkkkk.......rrrrrrrrrrrrrqqqqqqqqqpppppppmmmmmq" +
          "hfhkmmmmmmmkkkkkkkkkkkkkkkkkkkkk.......rrrrrrrrrrrrrrqqqqqqqqppppppppmmmkkllkmmmmmmmmkkkkkkkkkkkkkkk" +
          "kkkkkk.......qrrqqqqqqqqqqqqqqqppppppmmmmmmmmmmkkmmmmmmmkkkkkkkkkkkkkkkkkkkkkkkk..........mkkkhfffec" +
          "aa888akkhhffdc.aaaaaaaaaa88cffffdccca88888aafhfdcccd............rrqpkkhfca766647rrqpmkffd88888555555" +
          "4amppmkhf.4223347ampmkfffh............srqpmkhf86444437rrqpmhfd.aaaaa7777777cmqpmkhfh42222226mpmkhffh" +
          "............rqqpmkhf64333333mqqmkhffcaaaaa33222228mpmkhhfc21111114kmkhfd................qmkkfa443333" +
          "322dqkkhdcaaaaaa32222221cqkkkd7111111110dmhkhd................rpmpfa343333333drkkmccaaaaaa32222221ds" +
          "kmmc7111111110dqkmkd................rpmpfa333333333drkmmdcaaaaaa32222222fskmmc7011111110hqkmkd......" +
          "..........rpmpfc664444444hrkmmd812676322222222hskmmd8101111111kqkmkd................rpmpfc222222387k" +
          "rkmmd802776222222222hskmmd8102422222mqkmmd................rpmpfc332222388krkmmda03886222222222kskmmd" +
          "a102422222mqkmmd...............qrmmpfc333222388mrkmmda03886222222222kskmmda102422222pqkmmd.........." +
          ".....qrmmphd3332223aaprkmmda03886222222221mskmmda102422223pqkmmd...............rrmmphd3333223aaprkmm" +
          "dc02776222222221mskmmdc642422223qqkmmd...............rrpmphf4332223aaprkmmdc02664222222221mrkmmdc662" +
          "422224qqkmmdh..............rrpmphf866688accprkmmdc8aaaa886446787qrkmmdc664443378qqkmmdh............." +
          ".rrpmphfdcaa64443mrkmmdc23333337774221qrkmmdc12222236aqqkmmdh..............rrmmphfca8843332mrkmmfc22" +
          "222224433221qrkmmdc112222226qqkmmdh..............rrmmphf400133333prkmmfc22222210661221qrkmmdc1112222" +
          "26qqkmmdh..............rrmmphf400133333prkmmfd22222211882221qrkmmdc111222226qqkpmdh..............rrm" +
          "mphf400033333prkmmfd22222211882221qqkmmdd111122226qqkpmdh..............qrmmphf400023333qrkmmfd222222" +
          "11872111qqkmmdd111112226qqkpmdh..............qrmmphf400023332prkmmff21222210772111qqkmmdd111111117qq" +
          "kpmd...............rrmmphf422344444qrkmmff33333333664333qqkmmfd222221117qqkmmd...............rrmmplf" +
          "cccddfffcrrkmmff788aaaaaaaaa88qqkmmff78877626aqqkmmd...............rrmmplf744444443qrkmmff4444444443" +
          "3334qqkmmff232222127qqkmmdf..............rrmmplf633333332qrkmmff32222222222222qqkmmff111111117qqkmmd" +
          "f..............rrmmplf633333332qrkmmff32222222222222qqkmmff111111117qpkmmd...............rrmmplf7433" +
          "33332qrkmmhf32222222222223qqkmmff111111117ppkmmdf..............rrpmplf743333332qrkmmhf32222222222222" +
          "qqkmmff111111117ppkmmdf..............rrpmplf744333332qrkmmhf32222222222222qqkmmff111111116ppkmmdf..." +
          "...........rrpmplf744333332qrmmmhf32222222222222qqkmmfh111111116ppkmmdf..............rrppplfca887666" +
          "4qrmmmhf64444443233334qqkmmfh433344448ppkmmff..............rrpppllllfieeaaarrmmmhfaaaaaaa8355556qqkm" +
          "mfh88888888cppkmmff.............rssrqqpoolieeaaeorrppplle888888735556aqqkmmhkd888877akqqppmkk......." +
          "......sssrqqoolieeeaalrrrqqpolla6666653555eqqqppmokk865555eopppmkkkh.........qrrrrrrrqppqqqqqqqrrrrq" +
          "ppooolllkoookkkopqqqqpmmmpkooooooooppppmmkkh.......qqqqqqqrpllpqqrrrrrrrrppooooooooooooooooooppqmokk" +
          "kllllllielppppmkkh.......qqqqqqrrolnoqqqqqqqqqpllllloooooooooooooooopqoklllllllliielopmmmkkk.......q" +
          "rrrrrqolljlpqqqqqqqqqlllillooooooooooooooopqklllllllliie8eophkkkkk.....prrrrqqqlloqrrrrrrrrqqppllloo" +
          "opppppppoooooooooppppppoooooooooophhkkkk....prqrrqpppllooppqqqqppqpllllloppppppppmmooooooollppppkfff" +
          "ffflliookkkhhhkhh.pqqqqpppplllopqqqqqqppplloppppppmoooooooooolllliilppkffhfffieeppmkkhhhhhh..qqqqppp" +
          "plhilpqpppqpolliilooooooolllllllliiiiieeaipkhflkfddeaapphdddfhhhf.mpmpppppphfelqqpppkkleeeelooooooll" +
          "lllllliiiieeea8emlhddccccc85kphddddfccc4..............m....a86.eilllllhhhffffffieecccccaacklh...a67." +
          ".............."
    ],
    "heraldstone": [
      2, -16, 59,
      [
        "#33442a", "#495c3b", "#8b6b49", "#995f2a", "#998662", "#9c3505", "#a0ad94", "#a24911", "#a5691f",
        "#a56e34", "#ad771f", "#ae834b", "#b0a67f", "#b79a6b", "#b95a17", "#bd8323", "#c3782c", "#c78924",
        "#c7b386", "#cba870", "#cebf97", "#d09a58", "#d3c9a8", "#d99628", "#ddbe83", "#e2d8b7", "#ead3a5"
      ],
      "...................................ppp...................................................mmmkkkkkkkk" +
          "kkkkki..........................................mkkkkiiiiiiiiiii...................................." +
          ".......kmkkkkkkkkkiiiiicc.........................................mmmmkkkkkkkkkkkkcc................" +
          "........................ppppmmmmmmmmmmmmmiikk...................................pmmmmmmmmmmmmmmmmmmm" +
          "mmkic..................................mmmmmmmmmmmmmmmmmmmmmmicc..................................mm" +
          "mmmmmmmmmmmmmmmmmmmmicc..................................mmmmmmmmmmmmmmmmmmmmmmicc.................." +
          "................pmmmmmmmmmmmmmmmmmmmmmicc..................................pmmmmmmmmmmmmmmmmmmmmmicc" +
          "..................................mkkkkkkkkkkkkkkkkkkkkkccc..................................mkid339" +
          "94b99db99b492iiccd..................................mmkd3333b933d3333b33kkccc......................." +
          "...........mmmd3bbddddddddd4db4kkccc..................................mmmd9bdciiiicccccccckkccc....." +
          ".............................mmmd9bddiiiiiiiicccckkccc..................................mmmd3333d933" +
          "d334d333kkccc..................................mmmd3333d993j934j933kkccc............................" +
          "......mmmd9bddiiiiiiiiiijcmkccc..................................mmmd9bdiikkkiikkiiiimmccc.........." +
          "........................mmmd9bdiikkkkkkkiiiimmccc..................................mmmd3332dbbddbbdj" +
          "bbbmmccc..................................mmmd3333d93bd939j993kmccc................................." +
          ".mmmd9bdjiiiiiiiiiiickmccc..................................mmmd9bdiiiikiikiiiiimmccc..............." +
          "...................mmmd99bddddjjdddidddmmccc..................................mmmd377d988bb988d999km" +
          "ccc..................................mmmd99bddjjiijjdidddmmccc..................................mmmj" +
          "9bdiikkkkkkkkiiimmccc..................................mmmj9bdiikkkkkkkkiiimmccc...................." +
          "d22...........mmmj9bdjiiiiiiiikiiimmccc....................idc...........mmmj377d999bb998j993mmccc.." +
          "................mkkiiiiiiiiiii..mmmj333jbbbddbbbibb9mmccc..................mkijjdddjjjjjn..mmmd9bdii" +
          "kkkkkkkkkiimmccc....................d24bfffffffa..mqmj9bjiikkkkkkkkkkimmccc....................d244h" +
          "hhhhhha..pqqj9bjikkkkkkkkkkiimmccc....................d244hhhhhhha..pqqj8339dbbddbbbibbbmmccc......." +
          ".............d244hhhhhhha..pqqje773d88bl883i988mmccc....................d244hhhhhhha..pqqjebliiookoo" +
          "oiijjjmmccc....................d244hhhhhhha..pqqjebdiokkkkkkkiiiimmccc....................d244hhhhhh" +
          "ha..pqqjegljiiiokiiikiijmmccc....................d244hhhhhhha..pqqje755j888l888i883mmccc............" +
          "........d244hhhhhhha..pqqjeee3jbgbob99ibb9mmccc....................d244hhhhhhha..pqqjegljooooooooiii" +
          "immccc....................d244hhhhhhha..pqqjegllooooooooiiiimmccc....................d242ffffffha..p" +
          "qqlegllioooooooiiiimmccc....................d2............pqqle777jg89jgg8ogg8qmccc................." +
          "...d2............pqqle777jbg9ogg9ogg9qmccc....................d2............pqqleegljoooooooojjjqmcc" +
          "c....................d2............pqqleegljjooooooojjjqqccc....................d2............pqqlee" +
          "gljjjoooooojjjqqccc....................d2............pqqle7eljlljojljolllqqccc....................d2" +
          "............pqql5559jgegolgljgggqqccc....................d2............pqqlggljooooooooooooqqccc...." +
          "................d2............pqqlegljooooooooooooqqijc....................d2............pqqlegljooo" +
          "oooooooooqqjjd............mmkkimmkijiiikmqpppmpppppqqqqqqqqqqqqqqqqqqqkkkkkkkkk......mmkiimmkiijjloo" +
          "qqqppppqqqqqqqqqqqqoooooooiddccccccccc......mmkkkmkijjjjljqqqqqqqqqqqqqqqkqoijjllljokiccccccccccc..." +
          "....6kmkkkijjjjllqqppqqqqqqqqqqqikjdddllljqkcdddddcccccc..666666mmmkiccijjllqqqqqqqqqqqqqqqijddddbbb" +
          "biiicdddddddd4411.44.cc.k......ddikppppppppqqqqqojdckmic.44...cd421100000011"
    ]
  },
  "goat": {
    "brickhouse": [
      -2, -15, 68,
      [
        "#381405", "#3f2b53", "#52240d", "#543a6e", "#553a70", "#613116", "#674787", "#676c51",
        "#6f4c92", "#714122", "#75519a", "#757771", "#79539f", "#7a54a0", "#865836", "#92846c",
        "#956a46", "#967d56", "#9ca3a5", "#a19d75", "#a4764e", "#a5895e", "#b1906a", "#b99b75",
        "#bab8b7", "#c4aa87", "#cea075", "#d2af8b", "#d6ba98", "#e0d3c6", "#e1c3a0"
      ],
      ".....................................ssssssssssssssrrpnnnn.........................................." +
          ".....rrrpppppppppppnnlllllj..............................................rrrnnppppppppnnnlllll......" +
          "..........................................pnmnnnnnnnnnnmmlllll......................................" +
          "..........pqpppppppppppnmlllll................................................ppppppppppppppnlllll.." +
          "..............................................rrrrrrrrrpppppnlllll.................................." +
          "..............rrpppnnnnnppppmlllll................................................prrqg99552rrqllkkl" +
          "j.................................................rrrrk99552prrllkkkm..............................." +
          "..................rrrrk95552prrlkkkkm.................................................rrrrk99555prrl" +
          "kkkkl................................................ssrqqqqqqqqqqrrqkkkkkl........................." +
          ".....................rrrqqqqqqqqqqqrqkkkkkk..............................................rrrqqqqqqqq" +
          "qqqpnkeeegl............uuuuuuuuuuuuuuuuuuuuuussssssssrrrrrrqqqqqqqqqqqqqqqqqnmmllhlll...uuuuuuuuuuuu" +
          "uuuuuusssssssrrrrrrrrrrrrrrrrrrrqmrrrrrrrrrpnmlhhllllj..uuuuuuuuuuuuuuuuuusssssssrrrrrrrrrrrrrrrrrrq" +
          "kqrrrrrrrrrrrpnllllllhh.uuuuuuuuuuuuuuuuuusssssssrrrrrrrrrrrrrrrrrqlrrrrrrrrrrrrrrrnlllllhhluuuuuuuu" +
          "uuuuuuuuuusssssssrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrnlllllllluuuuuusssssssssssssssrrrrrrrrrrrrrrrrrrr" +
          "ppprrrpppppppppppppnllllllll.nnnnnnnnnnnnnnnnnnmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmlhhlllhhll.nnn" +
          "nnnnnnnnnnnnnmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmlllllhhhhhhhhll..nnnnnnnnmmmmmmmmmmmmmmmmmmmmllllll" +
          "llllllllllllllllllllllhhhhhgh.......nkggggggggggggggkkgggkkkklkgggggggggggeeeeeeeeeeeeeeeegggggg...." +
          "....kkkkkkkkkkkkkkkkgggggggggkgggggggggggggggggggggggggggggghggh........lkkkkkkkkkkkkkkkkkkkkkkkkkkk" +
          "kkkkkkgggggggggggggggggggggghggh........mllllkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkgkkkkkkgggggggggggghegh" +
          "........mkgknpppppppppppppmegmnnnnnnnnnnnnnnmgeglmmmmjjjjjjjjhegfegh........nmkkmpppppppppppppnggmnn" +
          "nnnnnnnnnnnnmggkhmmmnnjjjjjjjhgglghl........pmkknpppppppppppnpmggmmmmmmmmmmmmmmmmggklmmmmmmmmmmjjhgh" +
          "jhj.........ssnmnqqppppnnnnnnnme99eggggggggggghhheeklmmmmmmmmmmmmlhjjhj.........uupmqqqqqqqqqqqnmp86" +
          "63sssf3333jnnf113bpmmnnmmmmmmmmmlhhjjhj.........uuqmuuuuuuuusssploddddtttaddddotti466atsprrrrrrrrrrp" +
          "lhhjjhj.........uuqmsuuuuuuuuusrloddddtttaddddotti46datsnppprrrrrppplhhjjhj.........uuqmrug99292999s" +
          "loddddtttaddddotti46datrllge9595599hlhhjjhj.........uuqmruke9592999slscccctttaddddotti368atumlge9592" +
          "599fmhhjjhj.........uuqmruke9592999smnuuhghllfbb3bfmmmmjnppsrlge9552599lnlhjjhj.........uuqmruke9592" +
          "999umlkggggggggeeggeeeeeeggkllge9552599lnlhjjhj.........uuqmruke9292999umlmkggggggggggggggeeeeeekmge" +
          "9552599jnlhjjhj.........uuqmruke9292999umlrleeke9999555592999eeekmge9252559mnlhjjhj.........uuqmruke" +
          "9252599umlrmeele9955552250552eeekng99252555mnlkjjhj.........uuqmrug92252225umlrleeme9955522250222eee" +
          "lpg95220225jnlkjjhj.........uuqmruussssssssumlrleeme9955522250222geemsrpnnnnnnmslhhjjhj.........uuqm" +
          "ruuuuuuuuuusmmrleene9955522250222geemssssssssssslhhjjhj.........uuqmpssppppppppppnrleene995552225022" +
          "2ggekmnnnnnnnnnnmlhjjhj.........uuqmpssrppppppppppsleene9955522250222kgeknnnnnnnnnnnmlhjjhj........." +
          "uuqmpsssssrrrrrrrrsleene9955522250222kgeknppppppppppnlhjjhj.........uuqmpssssssssssssssleenee9555222" +
          "50222kgehnpppppppppppmhjjhj.........uuqmpssssssssssssssleenee955222220222kgehnpppppppppppmhjjhj....." +
          "....uuqmpssssssssssssssleenee955222220590kgehnpppppppppppmhjjhj.........uuqmpssssssssssssssleenege55" +
          "222220590kgehnpppppppppppmhjjhj.........uuqmqssssssssssssssleenegg55220220550kkehnpppppppppppmhjjhj." +
          "........uuqmqssssssssssssssleenee955220220220kkehnpppppppppppmhjjhj.........uunmqsssssssssssssrleene" +
          "9555220020000kgehnpppppppppppmhjjhj.........uunmqsssssssssssssrleene9955220020000kgehnpppppppppppmhj" +
          "jhj.........uunlnrsssssssssrrrrle9me9955220020000kkehnpppppppppppmhjjgl.........sskkmprrrrrrrrrrrrpl" +
          "e9m99952220020000kgegnpppppppppppmkljegg........nme9gkkkkkkkkkkkkkkle5m99552220020000kg9elmmmnnnnnnn" +
          "nlglleeg........nme9ekkkkkkkkkkkgggke2l99552200020000kg59ggggggggggggkghg9ee........mle5egkkkkgggggg" +
          "gggke0k99522200020000gg55eggggggggggegghg9eeb.......ml95eggggggggggggggke0k99522000000000gg55eeegggg" +
          "ggeeegghg9ee7........l95eggggggggggggggk92k95522222222222kg22eeeeeeeeeeeegghg5977..."
    ],
    "pottery": [
      -4, 2, 71,
      [
        "#24140c", "#491d13", "#583e24", "#652a1a", "#6b5233", "#745f41", "#764125", "#7f6f4e", "#877c5d", "#8c4930",
        "#8e896c", "#96927c", "#9e593b", "#a0441e", "#a2a68f", "#a48964", "#a65327", "#a86645", "#b29c7d", "#b8b397",
        "#c08b18", "#c09c36", "#c1bfb0", "#cfb930", "#d1cdb9", "#d1dc3d", "#d5bd9a", "#e5d413", "#e7e555"
      ],
      "...................................ab..............................................................." +
          "......bbb...................................eeeeeeeeee47755555455555554445beeeba...................." +
          "..............ooooifhiooom5447mmmma664jjjjfchfooojj.................................fimmmihhfmmmmhcc" +
          "hmmmmicccmmmmihhhoooef.................................abmmmihhfmmmmhccfmmmmichcomoojhhhoooe8......." +
          "..........................8ammmfccfoooohchfooooihccooooihhhoooe7.................................7aj" +
          "mmihhiqqqqhfhhooooihhcqqqqihffoooj7.................................7ajmmmojohggggqooooooooooohggggm" +
          "ommmj7.................................8aeeeeebehggggiejmmmmmjeeegggggee.eea5......................." +
          "............5422aabhggggfabmmmmmba8aggggd..4222....................................5442abbfhhhhfb.mm" +
          "mmmeaabggggd..2222....................................5442..bbiiiieb.mmmmmebabiiiii..2222..........." +
          ".........................5442...cgggdaa...mmmebaacccch..2222....................................5442" +
          "...cggggfa..mmmmebbbddddg..2222....................................5442...cggggfb...mmmebbbggdddj.52" +
          "22....................................5442...cggggfb...mmme...gddddi.4242..........................." +
          ".........5442...hggggf....mmme...gdddd..2262....................................5442...bhcgcj....eee" +
          "baaahggcfe.4266....................................5442...aabff........aaaab......4246.............." +
          "77777.................5442...aaba.........aaabb......2266..............jjjjj.................5544..." +
          "........................2266............afiiibfa7...............5544...........................2266." +
          "...........577777754...............5554...........................2666............78875555.........." +
          "......5554...........................2666............fff966648c..............5554..................." +
          "........2666..........chhhhhhhcccch.............5554...........................2666.........cccchhhh" +
          "hhcccc9............5554...........................2666.......4666669999666633337..........5554......" +
          ".....................2666......99ccchhhhhhhhhcccc999.........5554...........................2666...." +
          "..99ccchhhhhhhhccccc9999........5554...........................2666.....99cccchhhhhhhhccccc9999....." +
          "...5554...........................2666.....99cccchhhhhhhhccccc99994.......5554......................" +
          ".....2666....999cccchhhhhhhhccccc99996.......5554...........................2666....699cccchhhhhhhhc" +
          "cc99999964......5554...........................2666...9699cccchhhhhhhhhcc66999966......5554........." +
          "..................2663...9999c9cchhhhhhhhhcc999999965.....5554...........................2663..76999" +
          "c9cccddlllchhcccc9999999.....5544...........................2663..3699cccccgddpppkchccccc999966....." +
          "5554b..........................2663..3699cccccddgppplgcccccc9999636....5544b........................" +
          "..26638.6699ccccgddlpppngcccccc9996664....5544a..........................26637.13333636gddnngkpggc11" +
          "133111127....5544a..........................266372669ddgg6dddskddnhg999999999966....5444a..........." +
          "...............2663a3669999c9dddsnkkrkgg999999966664...44448..........................2661a166999999" +
          "ddkrrrrrkgd999996666664...44448..........................2661a233666999ddkrrrrrkgg9633333333458..444" +
          "27..........................23317511111111113kkkkk633111000000047."
    ],
    "tablethouse": [
      -4, -13, 73,
      [
        "#503f30", "#5d4d3d", "#656453", "#6b472e", "#6b5847", "#796855", "#835f45", "#88745e", "#90826d", "#9c917d",
        "#a2b993", "#a48364", "#a9a594", "#aea18a", "#b39673", "#b8ae9a", "#c0a788", "#c1b9a8", "#c6b498", "#cac4b4",
        "#d4bfa0", "#d4cdbe", "#dcd5c7", "#e0ccaf", "#e6e0d1", "#e7d9bf", "#f0ece0", "#f8f7ee"
      ],
      "...................................aa..............................................................." +
          "...qqqqollmoooo............................................................loommmmmmllll............" +
          "..............................................aaamoommmmmmmmhaaa...................................." +
          "..............rrrrqmmoooommmmmmmmommloqqq.........................................rrrrrrrrrrrrrqqomm" +
          "mmmmmooooooooooooom....................................qoppppppnnnkkknommmmmmmbbbbbbeeeeggg........." +
          "....................qrrrrrrqqqqqqqqqqqqqqqqommmmmmmhiiikkkjjjjjjlooommmp.....................rrrrrrr" +
          "rrrrrrrrrrrqqqqqqmmmmmmppmmmmooooooooooooooomom...................ppppppppppppppppnnnnnnnnmmmmmngeee" +
          "eegggggggggggggdddd.................rrrrrrrrrrrrrrrrrrrqqqqqqqqqmmmmooopppoooooooooooooooooooqqm...." +
          "......rrqrrrqqqqqrqqqqqqqqqqqoooooooolhfhhhjmoooooolllllllmoooooooqqommm......rqqqqqqoooommoqqqooooo" +
          "ljmmmmlllllllljffjjllllmhhhhhhhjmmlllljmjjjjj......rqqqqqmoooomjmoqqooooolhlmmmmmmlllllljhjlllljlhhh" +
          "hhhhjmmllllhhjjjjj......rqqqqqmoooomkmqqqooooojhlmmmmmmmllllllllllllffhhhhhhhjmmllllfcjjjjj......qqo" +
          "ooojmooolkmqqqooooojfjlmmmmmmmlllllllllllffhhhhhhhjmmllllffhhhhj.........lljhfdddd.877558jhffifddd.." +
          "......9888dfddddd9975555589hhdddd9............qqqojfff..511112qoomlhdd71111100000008lmmlhcc.00000088" +
          "lmmlhcc............rqqmjhff..541114qqomjfcc71111111110008mmmjhfch00000088lmmjfcc.............momljhf" +
          "974444119jmmjhfd41111111111001hlljfff400000022fljhcc...............omjlf95544444119ojjhd744411111111" +
          "1009mjjhc50000000009lhhfc...............qmjmf9554444444cojjld844444111111100cqhljd5000000000cmhjhc.." +
          ".............qmlmf9555544444cqjlld844444411111111frjljc7000000000fohjjc...............qmlmfd75555554" +
          "4cqjlld844444444411111fqjljc7000000000hojljc...............qmlmfd544440144fqjllc844441111111000hqjlj" +
          "c7110000000jojljc...............qmlmfd555541444fqjllc944444441111011hqjljc7111111110lojljc.........." +
          ".....qmlmfd555551455hqjllc944444444411011hqjllc8111111111lojljc..............oqmlmfd755551455hqjllc9" +
          "44444444441011jqjllc8111111111mojljc..............oqmlmfd755551455hqjllc944444444444011jqjllc8111111" +
          "114mojljc..............oqmlmfd755551455jqjllc944444444444011jqjjlc8111111114mojljc..............qqml" +
          "mhd755551455jqjllc944444444444111lqjjlc8111111112mojljc..............qqmlmhd755544445jqjlmc944111111" +
          "111100lqjjlc8111111114mojljc..............qqmlmhd775555555jqjllc944444400444441mojjlc8111111112mojlj" +
          "c..............qqmlmhd875555555jqjlmcd44444400444441mojjlc9111111115oojllc..............qqmlmhd87555" +
          "5555lqjlmcd44444400444441mojjlc9111111115oojllc..............qqmlmhd875555555lqjlmcd44444400444441mo" +
          "jllc9411111115omjllc..............qqmlmhd875555555lqjlmcd44444400444441mojllc9411111115omjllc......." +
          ".......qqmlmhd875555555lqjlmcd44444400444441mojllc9411111115omjllc..............qqmlmhd877555555lqjl" +
          "mcd54444400444441mojllc9441111117omjllc..............qqmlmhf987777777mqjlmcd55555444444444oojllf9444" +
          "444448oojllc..............qqmlmhf855566444mqjlmcd44444111111111oojllf9111111117omjllc..............q" +
          "qmlmhf855544444mqjlmfd44411111111111oojllf9111110007omjllc..............qqmlmhf855444444lqllmfg41111" +
          "111111111oojllf9111000007omjllc..............qqmlmkf854444444lqllmfg11111110000000oojllfd000000007om" +
          "jllc..............qqmlmki754444441lqllmff11100000000000oojllfd000000005omjllc..............qqmlmki75" +
          "4441111lqllmff10000000000000oojllfd000000005omjllc..............oqmlpki764411111lqllmff0000000000000" +
          "0oojllfd000000005mmjllcc.............oqmppkig9b877777mqlmmii56444444444444oolllfd444444468mmjllcc..." +
          "..........qqoppninkigggeeeoqlmmigeebbbbbbbbbbbboollmfdbbbb7777emmllldc............oqrooopnkgeebbbbiq" +
          "qmpmiib666666666666boollmifb6666667hmommlih...........orqqqopnnkkkkiiknqqqoppnkgebbbbbbbeegiooopnnkk" +
          "g7bbbeegppppnkii..........qqqqqqooooooqqqoooooooppnnnnpppppppnnnppppppnnnnnnnnnnnnnnnppppjh.......oo" +
          "ooopppppppoooooooppppppnnnppnnnnnnnnnnnnnnnnnnnnnkkkkkkkknnnppid.......poooppppppppppppppppppppnnnnn" +
          "nnnnnnnnnnnknnnnnnnnnnkkkkkkkkkknnnfd.......poooopppnnnppppppppnnnnnnnnnnnnnnnnkkkkkkkkkkkkkkkkkkkig" +
          "ggggikknif.....llpooooooooqqqqqqqqoopppnknnnnnnnnnnnkkkkkkkkenppppplmpoopplpppooomllj...opoomjkkiinp" +
          "ppppnkkkpppppnppppppppnnnnnnnnnnngnnnppjffifdddkkkppooommfc.2pppoliiiiikppppliiiinpnnpppppppnnnnnnnn" +
          "kkkkiiiigilmjfffd999dggnlmmmmmc992pppoliiiiggnmplffiiiknkinnnnnnnkkkkkiiigddee9988elhiggfd999ebejijm" +
          "mmmc9..ppooliigge7pmmffcfiidkignnnnnnnkkkkiiiggde99b8757jigggd9999737k9ilmmmc9......................" +
          "....iiiiiffgd......................5115.............."
    ],
    "heraldstone": [
      2, -16, 59,
      [
        "#5e7957", "#6d4b90", "#6d6b48", "#704d93", "#7a54a0", "#818765", "#844a19", "#8b5825", "#8c3508", "#997146",
        "#9b662d", "#9b805b", "#9eaa8a", "#a0926b", "#a55013", "#aca37e", "#ad7938", "#b08750", "#bda06f", "#bf6b1d",
        "#bfb99f", "#cab68a", "#cd9c5e", "#d18d40", "#d3c49e", "#d8b377", "#d8ceb0", "#e3c792", "#ead2a8"
      ],
      "............................................okk..........................................qqooooooooo" +
          "oooooool........................................qrrrlllllllllllllll................................." +
          ".......krrrrllllllllllllll........................................koooooooooooooooooo..............." +
          "........................qqqqqqqqqqqqqqqqqqqqqq..................................qqqooooooooooooooooo" +
          "oooff..................................qqqoooooooooooooooooookff..................................qq" +
          "qqooooooooooooooooookff..................................qqqqooooooooooooooooookff.................." +
          "................qqqqooooooooooooooooookff..................................qqqqooooooooooooooooookff" +
          "..................................qoollllllllollooooooookff..................................qooh777" +
          "7ha7aha76ha77llfff..................................qooh6666ha67hg66hg76oofff......................." +
          "...........qooi799hiidiiiddiih9oofff..................................qooi9hiiflllllllllfloofff....." +
          ".............................qooi9hillllllllllllkooffc..................................qooi7669ia79" +
          "ig77lg76llffc..................................qooi7669ia79ig77oh76lofcc............................" +
          "......qooiahilllllllllollloofcc..................................qooiahillllllllllllloofcc.........." +
          "........................qooiahillllllllllllloofcc..................................qooie667i979ih77l" +
          "ha7kofcc..................................qooi7679ihabiha7lha7kkffc................................." +
          ".qooiahilllllllllllllooffc..................................qooiahilllllllllllllooffc..............." +
          "...................qooiahiiilllllllllllooffc..................................qooi7667ig69mg77lg77lo" +
          "ffc..................................qooie667iga9ih77lh77loffc..................................qooi" +
          "ahilllllllllllllooffc..................................qoomahilllllllllllllooffc...................." +
          "ql............qooiahilllllllllllllooffc....................oif...........qoome667ig79mg7alha7liddc.." +
          "...............qqqollfkkkkkkkoooqoome77aih9biha9lha6liffc..................qooolhiiilllpillqoomahill" +
          "lllllllllllooffc....................ibdb33333331.fqoomgiillloollllllllooffc....................f95d3" +
          "4444441..sromahilllllllllllllooffc....................i9dd34444441..soome887ig69mg66lg77loffc......." +
          ".............i9dd4444444...srrme779phabiga7lha7loffc....................i9dd4444444...srrmehilllllll" +
          "lollllooffc....................i9dd44444441..srrmehilllllllllllllqoffc....................i9dd444444" +
          "41..srrmehilllllllllllllqoffc....................i9dd44444441..srrme886pg79mgaalgaakoffc............" +
          "........i9dd44444441..srrme886pge9mg76rga7koffc....................i9dd44444441..srrmegmplllllllllll" +
          "looffc....................i9dd44444441..srrmegmpllllllllllllooffc....................i9bb33333331..s" +
          "rrmehilllllllllllllqoffc....................i9............srrmeeeaphghphhhlmhhooffc................." +
          "...i9............srrme888pg6amge7pne8loffc....................i9............srrmejnmppppppplpmmiooff" +
          "c....................i9............srrmejnmppppppllpppproffc....................i9............srrmej" +
          "nmmppppppppppproffc....................i9............srrme8egpmgmpmnmpmmmroffc....................i9" +
          "............srrne88emgegmnjapnjerrffc....................i9............srrnjnpprrrrrrrrrrrrrrfff...." +
          "................i9............srrnjnmppprrrrrrrrrrrrlff....................i9b...........ssrnjnmpppr" +
          "rrrrrrrrrrrlff............qqqooqqoliioooossssssssssssssssssssssssssrollff....ok......qorrosolpprpmmp" +
          "ppprrrrrrrrrrrssssrrrrrrrrlfffffffffff......qoroooolipppmmmmmnmppprrrrrrrrrrrrlpmpprrlffffffffddd..." +
          "...orsqolilippmmnnnnnmpprrrrrrrrppllllimmpsofffffffddddd..fffckrqqoliiipmmmnnnjjprrrssssssrppplliipp" +
          "rrlffffffddddb52.ib2.fifkl...iiiiiplrrsssssssssspppprolifflllldddd5222000000"
    ]
  },
  "bull": {
    "brickhouse": [
      -2, -15, 67,
      [
        "#000000", "#2b1208", "#3f2314", "#48464a", "#502f1b", "#566b78", "#5e3e2c", "#6b4936", "#795739", "#8d6844",
        "#909294", "#928369", "#9e7a53", "#9eafb7", "#a63623", "#a83723", "#ad774a", "#ae865a", "#b18e65", "#b23a25",
        "#ba9568", "#bb8f5e", "#bb9f79", "#be3e28", "#c59d6e", "#cebda0", "#d0a97b", "#d1b087", "#d7cdc1"
      ],
      ".....................................pppppppppppppppppmm............................................" +
          "....pppppppppppppppppmmmm..............................................pprrrrrrrrrrrqrprmmmm........" +
          ".......................................rrlllllllllllorrmmmi........................................." +
          "......pploooooooooorppmmm................................................ppoqqqqqqqqqqrppmmm........" +
          "........................................ppoqqqqqqqqqqrppmmm........................................." +
          ".......ppoqq94422brqrppmmm................................................ppooo96442irqrppmmm......." +
          ".........................................ppooq96442brrrppicci......................................." +
          "........ppooq96444hrrrppicci...............................................ppoqqc6444hrrrppicci....." +
          "..........................................ppoqqqqqqqqrqrppicci......................................" +
          ".........ppoqqqqqrrrrqrppmiii...............................................pploooqqqqqqqrppkkii...." +
          "......ppppppppppprrppppppprrrr..rqqqqqqqqqqrrqkklhhhhhhclolommm.........prrrrrrrrrrrlorrrrrrrqoooomq" +
          "oooooooooooooqqqqooooooooommmmmc9hkkkkkrrrrrrrrrrrrlqrrrrrrrqoooloooooooooooooooooooooooooooommmmmh9" +
          "gikkkkrrrrrrrrrrrqlqrrrrrrrooooggloooooooooooooooooooooooookmmmmkc9gikkkkrrrrrrrrrrrqlqrrrrrrroooog9" +
          "gkkkkkkkkkkkkkkkkkkkkkkkkkkkomkkc8ghllkkrrrqqqqqqqqqlqqqqqqqqoookhgglkllllllllllllllllllllllllkkkkkh" +
          "99hllll.mmokkkkkkkllkkkkkkkkkkklkkhhllllhhhhhhhhhhhhhhhhhhhhhhhhhhhhchhhii...mkkkkkkiikkkklliiiiiiik" +
          "oihhhhhhhhhhhhhhhhhhhhhhhhhhcccchihhhhh.....mkkkkkkkkkkkkkkkkkkkkkkkkiiiiiihhhhhhhhhhhhhhhhhhhhhhhhi" +
          "iiiiii.....mmmi8878kkkooh998ckkkkkc8888iiiiic8888iiiihc7888iiiih97777iii......mmmh8867kooooc8868kkkm" +
          "m97777ikkki96777ikkii96777iiiii86777iii......mmmi9889ommmmc8869kkmmm98888ikkkic7887kkkkic7778ikkki97" +
          "778iii.......ookkiilommmmmkiiikmmmmihhhikkkkkhchhikkkkkhhhhikkkkihccchhhh.......mmooklkommmmmmkkkkmm" +
          "mmkiikkkkkkkiiiikkkkkkiiiiikkkkkihhhiii........rqqmooooommmmookmmmmmmmkkkkkkkkkkkkkkkkkkkkkkkkkkkkki" +
          "iiiiik........rrrqqooooooooooommmmmmmkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkk........rrrrqoooooooooooooo" +
          "mookllhhhhhihhhhhhhhiklllllllllkkkkkkkkk........rrrrqqoooooooooooomff5rprm5555pprrb555rppmhhhhhhlllk" +
          "kkkkkkk........rrrrqqqqqqqqqookhoannesssdjjjessssfjjepssrllllllllkkkkkkkkk........rrrrqokhhikkkkolhk" +
          "annesssdjjjjssssfjjjsssrhhccccc9cillkkkkk........rrrrrh941262226ihkannesssdjjjjssssfjjjpppm221221114" +
          "clkkkkkk........rrrrrlc61262226klkmff5mmmi5333978bbbbbiihc421241126ikkkkkkk........rrrrrkc62262227ok" +
          "omqqikoki766664649iiiilhh441241126kkkkkkkk........rrrrroh62264227okoqqqmmoo8666666666hkkillh44124112" +
          "6kkkkkkkk........rrrrroh62264227okoqqqmmoc67777767766kkkklh441241126kkkkkkkk........rrrrroh62264226o" +
          "koqqrqoo7777777677769kkklh441221126kkkkkkkk........rrrrroc42262226okoqqrqoc7777777677776ookki4212211" +
          "14lkkkkkkk........rrrrroc41242216oloqqqmo97777777677772kollh211121014kkkkkkkk........rrrrrrqibbhccch" +
          "lloqrqoo97777777677774iolggcc9ccccchklkkkkkk........rrrrrqqqqqqqqqqllorrqoo87777777677774iolggllllll" +
          "lhhhllkkkkk........rrrrrolllllllllllorrqmo87777777677774iklgggggggggggglkkkkkk........rrrrrqooookkkk" +
          "kloqrrqmo87777777677774ikklhhghhhgghhhllkkkkk........rrrrrqqoooooooooqqrrqoo87777777677774ikkllhhhhh" +
          "hhhhlllkkkkk........rrrrrqqqqqqooqqqqrrrqoo87777777677774ikkklllllllllllllkkkkk........rrrrrrqqqqqqq" +
          "qqqqrrrqoo87777777677774ikkklllllllllllllllkkk........rrrrrrqqqqqqqqqqrrrrqmo9l777777677774ikkklllll" +
          "lllllllllllkl........rrrrrrqqqqqqqqqqrrrrqmo8o777777677774iklllllllllllllllllllk........rrrrrrqqqqqq" +
          "qqqqqrrrqmo79777777677774ikllllllllllllllllllll........rrrrrrqqqqqqqqqqqrrrqmo76777777677774ikllllll" +
          "llllllllllllll........rrrrrqqqqqqqqqqqqrrrqoo76777777667774ikllllllllllllllllllll........rrrqqqqqqqq" +
          "qqqqqqqqqqoo76677777667764ikllllllllllllllllllll........rqqqqqqqqqqqqqqqqqqqqoo76666777666664hllllll" +
          "lllllllllllllll........rqqqqqqqqqqqqqqqqqqqqoo76666667466664hlllllllllllllllllllll.......rrrrrqqqqqq" +
          "rrrrrrrqqqqok76666666466664hlllllllllllllllhhhhllli.....qqqqqqqqqqqqqqqqqooooklk76666666466662hlgggg" +
          "gggggggggggggggggh.....qqqqqqqqqqqqqqqqqloolhlk66666666466662hhggg99ggggggggggggggggh.....qqqqqqqqqq" +
          "qqqqqqqllolghl64666666446442chgg989ggggggggggggggggh.......kokokkoooooooqqllolggh64444444444442cc997" +
          "699c999999999999999.."
    ],
    "pottery": [
      -3, 3, 69,
      [
        "#2f281a", "#51160d", "#5e5133", "#64301d", "#7d856d", "#7f2718", "#81442d",
        "#8a5d3c", "#947453", "#9dad8a", "#9f6b0e", "#a45640", "#a58d6c", "#ab7859",
        "#b3901f", "#c0aa8e", "#c2470c", "#cec4b2", "#da6011", "#f57700", "#ffa508"
      ],
      "8888888888888888888888888888888888888................................7777777777777777777777777777777" +
          "777777................................cfff8777cfff8777cfhf8777cfff7777cfff8........................." +
          ".......fhhh8777fhhhc777fhhhd777fhhh8777fhhhc................................hhhhcccffhhhcccfhhhhcdcc" +
          "hhhhcccchhhh.................................hhhhcdcffhhhcdcfhhhhcdcfhhhhddcchhhhf.................." +
          "..............hhhhdddfffffd8dchhhhcdcfffff88dchhhhf................................hhhh766666666666f" +
          "hhh867766666663fhhhf.................................ffh767777777777cfff877777777763fhff............" +
          ".......................8827..777777...7329c...777778.8778...................................873...77" +
          "7777..eaaaa....7777b..7367...................................863....fffff..aaaaa8...fffff..7337....." +
          "..............................863...fiiggd..eeaaad...iiigd..7337...................................8" +
          "63...diiggb..eeeaad...iiigi..7337...................................863...diiggd..eeeaad...iiigg..73" +
          "37...................................863...hhffff..eeeaad...hfffh..7337............................." +
          "......863....g6653..eeeaad...gbbbb..7337..............bbbb8d...............863.77776666667aaa6777765" +
          "555688337.............b66667bd..............863.777777766666666666666666678337.............655556bdd" +
          ".............863.............38....778.888..667............b6555556bd.............863..............." +
          ".............667............b5555556bd.............863............................667.............55" +
          "55555bd.............863............................767.............6555555b..............863........" +
          "....................766.............8555555b..............863............................766........" +
          "....b63113356b.............863............................766.........bbbbbbbbbbbbdddd..........863." +
          "...........................766.........bbbbbbbbb66667bdc.........863............................766." +
          ".......b666b66665555566bd.........863............................766........b666666655533356bdc....." +
          "...863............................763......dbbbbbbbbbbbbbbbbdddddd......863........................." +
          "...763....dbbbbbbbbbbbbbbbbbbbdddddd.....863............................763....dbbbbbbbbbbbbbbbb7766" +
          "67bbd.....863............................763....bbbbbbbbbbbb666633333666bd.....863.................." +
          "..........763....bbbbbbbbbbb6666633333666b8d....863............................763....bbbbbbbbbbb666" +
          "66533335667bd....863............................763...bb6536bbb6666665333331135688d...863..........." +
          ".................763..bbbbb5115666555333311116b66778d..863............................763.dbbbbbb551" +
          "15iiiggg51115bb6666788..863............................763.86bbbbb6651gkkkjjii55bbb66666678..733...." +
          "........................763.b6bbbbb6655ikkkjjiigbbb666666678..733............................7618b6b" +
          "bbbb5555ikkkjjiigbd7666666677..733............................761866bbbbb5555gkkkjjiigbb7666336667.." +
          "731............................731866bbbbb55515kkkjjig56b6663333667..731............................" +
          "731.66bbbbb55111gkjjjig5576633333367..730...........................4630223366761111115gggg555563311" +
          "11137"
    ],
    "tablethouse": [
      -5, -13, 74,
      [
        "#4b3c2f", "#5c4a39", "#685342", "#715d4b", "#81684e", "#8b765e", "#91846f", "#a0ba8f", "#a2947d", "#a78864",
        "#b7a78c", "#b9976c", "#bfb6a1", "#c29c31", "#c49b1e", "#ccb797", "#ccbfa8", "#d4c8b2", "#d9a906", "#dad0bb",
        "#dfd7c4", "#e3bc01", "#e7dfcf", "#ebdcbd", "#ece6d7", "#efdc81", "#f2efe2", "#f3eaa2", "#f5ed7c"
      ],
      "....................................77.............................................................." +
          "....qqqqqqqqqqqqqq.k.......................................................qqqqoooqqqooooooooqo....." +
          ".................................................omnnnnnnpssspnnnhhjjg.............................." +
          "...................qqqqqqqqqqqrillidoqqqqqqqqqm..........................................qqqqooooooo" +
          "ooooriiildjmoooommmmmoooo......................................omnnnnnnnnnnnnrsiiilefhjnnnjjjjjjjjh." +
          ".................................qqqqqqqqqqqqqqqqqqqsiiiiehoqqqqqqqqqqqqqqooj......................." +
          "...qqqoqqqqqqqqqqooooooooqsellidhmoooooooooooooooomomk.......................mooommmnnnnnnnnnnnnnnnn" +
          "siiiidfhnnnnnnnnnnnnnkkjjjjj...................qqqqqqqqqqqqqqqqqqqqqqqqqqonrrrrnnmooooooooooooommmmm" +
          "mmoomm.............moooooommmmoooqommmmmmmmmmmoommmmmmmoommmmmmmmkkkmooomkkkmkkkkkk.........omkkkkkk" +
          "kkkkjjjkmkkkkkkkjjkjkknnnnnnnmokjjjjjjjjjjhjkmjjjjjjhhhhhh........okkkkkkkkkkkjfgjkkkkkkkkjjjjfghjjj" +
          "jjnnokkjjjjjjjjjffhkjjjjjhhhhhhh........mkkkkkkkkkkkjffhkkkkkkjjjjjhffhhjjjjjnokjjjjjjjjhhffgkjjjjjh" +
          "hhhhhh........mmkkkkkkkkkkjffhkkkkkjjjjjjhffghhjjjjnmkjjjjjjhhhhfafjjjhhhhhhhhhh.........hhhhhhhffff" +
          "ffffffgggggffaaaaaaffffffffffffffaaaaaaaaaafffffaaa.............oommkhggg9bbbbbammmkhgffabbbbbbbbbbb" +
          "bhmmmjffcc5333334kkkjgcccc............ooomkjhhh569555aoommjhggabbbbbbbbbbbbjommkhggc5222224mmkkhggcc" +
          ".............kkkjjhg81111113ahkjjhgfb999999999995ahjjjhgc820001116chhhgcc...............kjhhc8221111" +
          "1218jhhgfa99999999999955ajhhgc6100001100ahggcc................okjhca222211111amjhhca55555555555544am" +
          "jhgc6111110000cmhggc................okjhga222221111cmjhhc811111111111111amjhhc6110000000hmjhgc......" +
          "..........okjhga332222211cmjhhc822111111111111cmjhhc6111000000hmjhgc................okjjga333322222c" +
          "mjhhc822211111111111cojhhc8111100110jojhgc................okjjga333332222gmjhhca32222111111111cojhhc" +
          "8111111110kojhgcc...............okjjgc333333222hojhhca33222221111111gmjhhc8111111110kojhgcc........." +
          "......okjjgc333333332hojhhca33322222222111gmjhhc8111111111kojhgcc...............okjjgc443333333hojhh" +
          "ca33322222222221hmjhhc8111111111mojhgcc...............okjjgc444333333jojhhca33332222222222hmjhhca111" +
          "111111mmjhgcc...............okjjgc888888888kokhhcc88888888886665jojhhca555555555mmjhgcc............." +
          "..okjjgc433322012kmjhhcc23222222222211jojhhca111111111oojhgcc..............mokjjgg433333012kojhhcc23" +
          "322222222221kojhhca111111111oojhgcc..............mokjjgg533333013mmjhhcc33332222222221mojhhca1111111" +
          "12oojhgcc..............mokjjgg533333013mmjhhcc33332222222221mojhhcc111111112oojhgcc..............mok" +
          "jjgg533333013mmjhhcc33322222222221mojhhcc111111112oojhgcc..............ookjjgg533333003mmjhhcg333222" +
          "22222221oojhhcc111111112oojhgcc..............ookjjgg533333003mmjhhgg32222222222221oojhhcc111111112qo" +
          "jhgcc..............ookjjgg533333013mmjhhgg32222222222211oojhhcc111111112qojhgcc..............ookjjgg" +
          "888868886oojjhgg88886666666665oojhhcc555545555qojhgcc..............mmkjjhg532222222oojjhgg3222222222" +
          "2221oojhhcc111111012qojhgcc..............mokjjhg533322222ookjhgg32222222222222omjhhgc111111002qojhgc" +
          "c..............mokjjhg533222222oojjhgg32222222222222mmjhhgc111111002qojhgcc..............mokjjhg5222" +
          "22222oojhhgg32222222222212mmjhhgg111111002oojhgcc..............mokjjhg522222222oojjhgg32211111111112" +
          "mmjhhgg111000001oojhgcc..............mokjjhg422222221oojjhgg21111111111111mmjhhgg100000001omjggcc..." +
          "...........mokjjhg411222221oojjhgg21111111111111mmjhhgg100000001omhggcc..............mokjjhg41111111" +
          "1oojjhgg21111111111111mmjhhcg100000001mmhggcc..............mmkjjhg866565566omjjhgg55555555555554mmjh" +
          "hcc444333334jkhggcc.............kmomkjhga4444446goomkhgga433333333335ammkjhgf83222222cjkkhhgc......." +
          "......mmkhgfffa444454annjhgfffa423344444448jjjhgffaf4222224ghhgffaaa..........mmooooommmmkkkkkmooomm" +
          "mnnnkhhhhjjjjjjjkmmkkkjjjhgggggggjjjhhhgggc........mooommmnmmmmommmmmmnnnnmmmmmmmmmmmmmnnnnnnnjjjjjj" +
          "hhhhhggggggggggggc.......moommmnnnnnnnnnnnnnnjhjnnnnnnnnnnjjjjhhhhhgfffffgffffffffffffcccggc.......o" +
          "oooomnmmooooommmmnnjjnmmmmnnnnnnnnnjjjjjhhhhgghhhhgggggggggggcgggc....koooqqqqqqqqqqqqqqqqooooqqqqqq" +
          "ooooooooooooooooommoommmmmmmmmmmmkkjhhggcc..mommmmmmooommomkkkkjjjjmmmmmmkkkkkjjjjjhhhhhhggggghmkkkk" +
          "gggghgcccgccccccc.mooooommoooooomjhhhhhhhmmmmmkkkjjjhhhhgggggggggfffgmmhhgcccgggccgccccccca.mooooomm" +
          "oooommkhhhhgghhkmmmmkkkkjjhhhhgggggggffffaagkgccccccggcccccccccca3.mmmmoomoooommkhhhhgfgfkmmmmkkkjjj" +
          "hhhhggggggfffaaabfjcacccccggfcggccccca63.............j............jjhhhhggggggf......89964488666...." +
          ".............."
    ],
    "heraldstone": [
      2, -16, 59,
      [
        "#5d3427", "#624937", "#7f523e", "#7f765b", "#8c8d77", "#8f2e1e", "#995d24", "#a33522", "#a34c3a", "#a68a51",
        "#aaa983", "#ad9d6d", "#ae4610", "#b43a25", "#ba6a51", "#bcb59e", "#be3e28", "#be5d1b", "#c19161", "#c47433",
        "#cec4b2", "#cf8c4b", "#d3a671", "#d7b88d", "#d8a054", "#dbc6a3", "#ded1b9", "#e2d9ca"
      ],
      "................................rrrrrrrrrrrqqpn............................................qqqqqqqqq" +
          "qqqpnmm...........................................qrqqqqqqqqqqpnmm.................................." +
          ".......fqqqqqqqqqqqqqqqnmmm.......................................fqqqqqqqqppppqqqnmmm.............." +
          ".........................fqqqqqqpppoopqqqnmmm...................................rrqpppqqqqqppnoonqqr" +
          "qknafff................................rqqppmpqqqqppnolmpqrrkabbb.................................rq" +
          "qpnompqqpppnojjnqqqkabbb.................................kqnolhlnpqppnnojhmqrqkb999................." +
          "................rrpnnnnqqrqpnnoopqqrrqna99.................................rqpnmmnpqqqppnoopqqrrqqfb" +
          "b.................................qqpnolmnpppppnolnpqqrqqfbbb................................qqpmljm" +
          "npqqppnojinpqrqffb9b................................qqpmllmnkqqqnmoompqqrrfab9......................" +
          "...........qqpnolmpkqqqpnnmnpqqrqkaa..................................qqnmmmnpkqqqpnnnnpqqqkab9b...." +
          ".............................qqpmmmnppqqqpnnnnpqqrqbb9b.................................qqpmllmnn6c6" +
          "pjhhjjjlrqa99b.................................qqpmlmmnn8c8nccchhhjrqa99b..........................." +
          "......kqpmnnpppqqqqnoonnpprqabib.................................kqpmnppppqqqqnmmnppqrqabmb........." +
          "........................kqpmnnppqqqqqnmmnppqrrabmb.................................kqpmlmmnn666phhhh" +
          "jlirrabmb..................................pnlomnnpeeepjhhjjllqqbiib................................" +
          "..knjmnppqqqqqnmlomnpprb9jb..................................knjlnppqqqqqpmllmnpprb9jb.............." +
          "...................kqnimppqqqpqqpnmmnnpprb99b................................qqqpnnqqqqpmmqqqqqqqrrq" +
          "bbbbb...............................qqqpnnqqqppmmqqqqqqqqqqbbbbb................................qqnn" +
          "nqqqqppqqqqqqqqqqqbbbbb................................qqnmnqqqqqqqqqqqqqqqqkbbbbb.................." +
          "..............qqnmpqqqqqqqqqqqqqqqqkbbbbb...............01121555555d51111qqnllmnnneeeqllliiinqkbba9b" +
          ".................100dgggggg7kqqkqqnllmnnn6ccphcchccikkabab...................20dgggggg7....qqnonpppp" +
          "qqqqmoomnnkqqabab...................20dgggggg7....qqnoppppqqqqqnmonppqqqbaab...................20dgg" +
          "ggggb....qqnonpppqqqqqnmmnppqrqbaab...................20dgggggga....qqnllinnncccphcchjjmrqbaab......" +
          ".............20dgggggga....kqnomnpppiiipjjjlllnrqaaab...................21dgggggda....kqnlppppqqqqqn" +
          "monppqrqbaab...................21dgggggda....kqplppppqqqqqnmonppqrqaaab...................21dggggg7a" +
          "....kqnlmnpppnnnqmilmnpprqabib...................22dggggg7a....kqpolmnnncccpccchhhjrqa99b..........." +
          "........22dgggggda....kqpmpppppnmmqijlimmmrra99b...................22adggggda....kqpmqkkqqqqqrnmmnpp" +
          "qrra96b...................22abggggaa....kqpmqkppqqqqqnmmnppqrra969...................21..dgg.......k" +
          "qpomnpppmmnqmllmnpqrra969...................21...d........kqpolmnnncccphchhhjlrra969................" +
          "...22............kqponppppmmiqljjllomrra969...................22............kqpoppppqqqqqnomnpqqrqa9" +
          "69...................22............kqpoppppqqqqqnomnpqqrqa969...................22............kqpomn" +
          "nppnnpqmllmnpqrra969b..................22............kqnljlmnpcccphccchhjrra969b..................22" +
          "............kqnolomnn888phccchhhrqa9699..................22...........qqpnmmnppqqqqqqpnonqprqab999.." +
          "................22...........qqpnmonpppqqqqqpmomqqqpai999..................22.......rrrrrqqpnnpqqqqq" +
          "qqqpmomqqqpabbbbaa........rq.rrrrqqqrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrkkfkkkkfff.....qrrfrqkkkkkkqqqq" +
          "qqqrrrrrrrrrrrrrrrrrrrrqrrrkkfffffffff....nnqrrqkkkkkkkkqqqqqqqqqrrrrrrqqqqrrrrrkminrqneaffffkkfff4." +
          ".nmmkkkkkkkkkkkkqqqqqqqqqrrrrqqqqqqqrrrkb9ikpi82afffkkffffaanmifkkkkkkkkkkkqqqqqqqqqqqqqqqqqqqrrqkf3" +
          "29fne823affkkkfff..mi9afk...........kkkkkkkqqqqqqqqqqqqkb31019b210044afkfaaa"
    ]
  }
};
