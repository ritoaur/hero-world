"use strict";
/* Ancient buildings from the low-poly model, in the game's dots: made by pieces.py. x and y from the plot's
   corner, width, colours, one letter for each dot */
const PIECES2 = {
  "brickhouse": [
    -2, -15, 67,
    [
      "#000000", "#1373a7", "#257cb2", "#286d9c", "#2b1208", "#3f2314", "#48464a", "#502f1b", "#566b78", "#5e3e2c",
      "#63879e", "#6b4936", "#795739", "#8d6844", "#909294", "#928369", "#9e7a53", "#9eafb7", "#ad774a", "#ae865a",
      "#b18e65", "#ba9568", "#bb8f5e", "#bb9f79", "#c59d6e", "#cebda0", "#d0a97b", "#d1b087", "#d7cdc1"
    ],
    ".....................................pppppppppppppppppnn............................................" +
        "....pppppppppppppppppnnnn..............................................pprrrrrrrrrrrqrprnnnn........" +
        ".......................................rrmmmmmmmmmmmorrnnnk........................................." +
        "......ppmoooooooooorppnnn................................................ppoqqqqqqqqqqrppnnn........" +
        "........................................ppoqqqqqqqqqqrppnnn........................................." +
        ".......ppoqqd7755frqrppnnn................................................ppoood9775krqrppnnn......." +
        ".........................................ppooqd9775frrrppkggk......................................." +
        "........ppooqd9777jrrrppkggk...............................................ppoqqg9777jrrrppkggk....." +
        "..........................................ppoqqqqqqqqrqrppkggk......................................" +
        ".........ppoqqqqqrrrrqrppnkkk...............................................ppmoooqqqqqqqrppllkk...." +
        "......ppppppppppprrppppppprrrr..rqqqqqqqqqqrrqllmjjjjjjgmomonnn.........prrrrrrrrrrrmorrrrrrrqoooonq" +
        "oooooooooooooqqqqooooooooonnnnngdjlllllrrrrrrrrrrrrmqrrrrrrrqooomoooooooooooooooooooooooooooonnnnnjd" +
        "ikllllrrrrrrrrrrrqmqrrrrrrrooooiimooooooooooooooooooooooooolnnnnlgdikllllrrrrrrrrrrrqmqrrrrrrrooooid" +
        "illlllllllllllllllllllllllllonllgcijmmllrrrqqqqqqqqqmqqqqqqqqoooljiimlmmmmmmmmmmmmmmmmmmmmmmmmlllllj" +
        "ddjmmmm.nnolllllllmmlllllllllllmlljjmmmmjjjjjjjjjjjjjjjjjjjjjjjjjjjjgjjjkk...nllllllkkllllmmkkkkkkkl" +
        "okjjjjjjjjjjjjjjjjjjjjjjjjjjggggjkjjjjj.....nllllllllllllllllllllllllkkkkkkjjjjjjjjjjjjjjjjjjjjjjjjk" +
        "kkkkkk.....nnnkccbcllloojddcglllllgcccckkkkkgcccckkkkjgbccckkkkjdbbbbkkk......nnnjcc9bloooogcc9cllln" +
        "ndbbbbklllkd9bbbkllkkd9bbbkkkkkc9bbbkkk......nnnkdccdonnnngcc9dllnnndccccklllkgbccbllllkgbbbcklllkdb" +
        "bbckkk.......oollkkmonnnnnlkkklnnnnkjjjkllllljgjjkllllljjjjkllllkjgggjjjj.......nnoolmlonnnnnnllllnn" +
        "nnlkklllllllkkkkllllllkkkkklllllkjjjkkk........rqqnooooonnnnoolnnnnnnnlllllllllllllllllllllllllllllk" +
        "kkkkkl........rrrqqooooooooooonnnnnnnllllllllllllllllllllllllllllllllllll........rrrrqoooooooooooooo" +
        "noolmmjjjjjkjjjjjjjjklmmmmmmmmmlllllllll........rrrrqqoooooooooooonaa8rprn8888pprrf888rppnjjjjjjmmml" +
        "lllllll........rrrrqqqqqqqqqooljoe223sssh1113ssssa113pssrmmmmmmmmlllllllll........rrrrqoljjkllllomjl" +
        "e223sssh1111ssssa111sssrjjgggggdgkmmlllll........rrrrrjd74595559kjle223sssh1111ssssa111pppn554554447" +
        "gmllllll........rrrrrmg94595559lmlnaa8nnnk8666dbcfffffkkjg754574459klllllll........rrrrrlg9559555bol" +
        "onqqklolkb9999797dkkkkmjj774574459llllllll........rrrrroj9559755boloqqqnnooc999999999jllkmmj77457445" +
        "9llllllll........rrrrroj9559755boloqqqnnog9bbbbb9bb99llllmj774574459llllllll........rrrrroj95597559o" +
        "loqqrqoobbbbbbb9bbb9dlllmj774554459llllllll........rrrrrog75595559oloqqrqogbbbbbbb9bbbb9oollk7545544" +
        "47mlllllll........rrrrrog74575549omoqqqnodbbbbbbb9bbbb5lommj544454047llllllll........rrrrrrqkffjgggj" +
        "mmoqrqoodbbbbbbb9bbbb7komiiggdgggggjlmllllll........rrrrrqqqqqqqqqqmmorrqoocbbbbbbb9bbbb7komiimmmmmm" +
        "mjjjmmlllll........rrrrrommmmmmmmmmmorrqnocbbbbbbb9bbbb7klmiiiiiiiiiiiimllllll........rrrrrqoooollll" +
        "lmoqrrqnocbbbbbbb9bbbb7kllmjjijjjiijjjmmlllll........rrrrrqqoooooooooqqrrqoocbbbbbbb9bbbb7kllmmjjjjj" +
        "jjjjmmmlllll........rrrrrqqqqqqooqqqqrrrqoocbbbbbbb9bbbb7klllmmmmmmmmmmmmmlllll........rrrrrrqqqqqqq" +
        "qqqqrrrqoocbbbbbbb9bbbb7klllmmmmmmmmmmmmmmmlll........rrrrrrqqqqqqqqqqrrrrqnodmbbbbbb9bbbb7klllmmmmm" +
        "mmmmmmmmmmmlm........rrrrrrqqqqqqqqqqrrrrqnocobbbbbb9bbbb7klmmmmmmmmmmmmmmmmmmml........rrrrrrqqqqqq" +
        "qqqqqrrrqnobdbbbbbb9bbbb7klmmmmmmmmmmmmmmmmmmmm........rrrrrrqqqqqqqqqqqrrrqnob9bbbbbb9bbbb7klmmmmmm" +
        "mmmmmmmmmmmmmm........rrrrrqqqqqqqqqqqqrrrqoob9bbbbbb99bbb7klmmmmmmmmmmmmmmmmmmmm........rrrqqqqqqqq" +
        "qqqqqqqqqqoob99bbbbb99bb97klmmmmmmmmmmmmmmmmmmmm........rqqqqqqqqqqqqqqqqqqqqoob9999bbb999997jmmmmmm" +
        "mmmmmmmmmmmmmmm........rqqqqqqqqqqqqqqqqqqqqoob999999b799997jmmmmmmmmmmmmmmmmmmmmm.......rrrrrqqqqqq" +
        "rrrrrrrqqqqolb9999999799997jmmmmmmmmmmmmmmmjjjjmmmk.....qqqqqqqqqqqqqqqqqoooolmlb9999999799995jmiiii" +
        "iiiiiiiiiiiiiiiiij.....qqqqqqqqqqqqqqqqqmoomjml99999999799995jjiiiddiiiiiiiiiiiiiiiij.....qqqqqqqqqq" +
        "qqqqqqqmmomijm97999999779775gjiidcdiiiiiiiiiiiiiiiij.......lololloooooooqqmmomiij97777777777775ggddb" +
        "9ddgddddddddddddddd.."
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
    2, -16, 58,
    [
      "#5d513a", "#684928", "#7a5c33", "#7d795c", "#8f5f2a", "#927142", "#94956e", "#9cad90", "#a98f60",
      "#aa4a2a", "#ac6034", "#ae8043", "#b0a179", "#b6ae8d", "#be9853", "#c0aa6f", "#c1b086", "#c5b999",
      "#c8653a", "#d0c29e", "#d3b555", "#d8cbae", "#dfbf7f", "#e7d1a1", "#ede4cd", "#f5f2dc"
    ],
    "................................jjjllllllllll.............................................hhhhhhhhhj" +
        "jlll..........................................lljhhhhhhhhhjjjjjll..................................." +
        "....hhhhhhhhhhhhhhhhjjj.......................................hhhhhhhhhhhhhhhhjjj..................." +
        "...................jhhhhhhjnjhhhhhhhjll...................................loolhhhhhgmmmghhhhhhjjhhh." +
        "................................llljhhhhhgffmmjjhhhhjjddd.................................llljhhhhhg" +
        "ffmmjjhhhhjjddd.................................llljhhgfffffnnmfdhhhjjddd..........................." +
        "......llljhhg8fffffff8ghhhjjddd.................................lllhhhhcffffffechhhhjjccd..........." +
        "......................lllhhhhdcffffb8ghhhhjjccd.................................lllhhhhhgcff88cdhhhh" +
        "jjcdd.................................lllhhhhhgcffcccdhhhhjjddd.................................lllg" +
        "hhhhggffccghhhjhjjddd.................................lllghhhhggggggghhhjhjjddd....................." +
        "............lllcgggggccgggggggggjjddd.................................lljdc8b8852dc88b5c82jhddd....." +
        "............................lljdc858852gc88b5c82hhccc.................................lljdc88cc88ggc" +
        "c88gc6jhccc.................................lljdcghhhhghhhhghhhhjhccc..............................." +
        "..lljdcghhhhhhhhhghhhhjhccc.................................lljgc858c525g852cc55jhccc..............." +
        "..................lljgcb55c522f822c852hhccc.................................lljdcgghhhhhhhhhhhhdhhcc" +
        "c.................................lljgcghhhhhhhhhhhhhdhhccc.................................lljdcccg" +
        "gccggcccggcchh6cd.................................ljjdc55c822885228c42hh8cd........................." +
        "........ljjdc558822885228c42hh8cd.................................ljjdcghhhhhhhhhhhhgghhddd........." +
        "........................ljjgchhhjjjjjjjjjjjhhhddd.................................ljjgcghhhhhhhhjjjj" +
        "jhhhddd.................................lljdcb55f522cc58g511chddd...................0388888c863...ll" +
        "jgf888f855cc88f521chdcd...................02iiiiiib22...lljgfhjjjjjjjjjjjjjhhhccd..................." +
        "00aaaaaaa10...lljgfhjjjjjjjjjjjjjhjjccd...................00aaabaaa10...lljgfcchgggghggghgggjjddd..." +
        "................00aaakkii11...lljgfb5g8218f522c821jjddd...................00aaekkei11...lllgfb5ff528" +
        "f552c821hjddd...................00abkkkkb11...lllgfhjjjjjjjjjjjjjhjjddd...................00akkkkkk1" +
        "1...lllgfhjjjjjjjjjjjjjhjjddd...................004ekkkke11...lllgffggggghhhhhjhggjjddd............." +
        "......0049abbai11...lllgfbbfe118e444c844hjddd...................004aaaiii21...lllgfbbee11be444ce42jj" +
        "ddd...................00aiiiiii21...lllgfjjjjjjjjjjjjjhgjjddd...................02aiiiiii42...lllgfj" +
        "jjjllllljljjjjjjddd...................00aiiiiii42...lllgfgghhghhjjjjjjjjjjddd....................3.." +
        "..........llngfbafe44bbmeegeb5jjddd.................................llngfb5fe44bbfeefeb5jjddd......." +
        "..........................llngfmjnnnnnnmffmgfejjddd.................................lnnmfmjnnnnnnmmm" +
        "nnmfjlghd.................................nnnmkffmmmjnnmmmnnmmllglg................................." +
        "nnnmeaa4mb45k445mb44jlggg.................................nnnmeaaakb45k445fb44jlggg................." +
        "................nnnmmnnnnnnnnnnnnnnnmnmgg.................................nnmmmmmnnnnnnnnnnnnnmnmgg." +
        "................................mmmkkkkmmmmmmmmmmmmmenmfe...........lollloooooooooooooooooopppoooooo" +
        "oooooooooooooopppoolll....oolhhhhhhhhhhhhhhhhjjjhjjjjjjjjjjjjjjjjjjlllllljdhhhhh....lllhhhhhhhhhhhhh" +
        "hhhjjjhjjjjjjjjjjjjjjjjjjlllllljdhhhhd.....dhhhhhhhhhhhhhhhhhhjhhjjjjjjjjjjjjnjjjjjjllllljdhhhhc7777" +
        "777dddddddccdddddddgggghhhjjjjjjhjjmjhhjjjllllljdhddd.......................................858....." +
        "............"
  ]
};
