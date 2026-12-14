/* =====================================================================
   Trust Me Baby! – Begriffe
   ---------------------------------------------------------------------
   Felder je Eintrag:
     id   dauerhaft und eindeutig (der Spielstand merkt sich gespielte ids).
          Nie umbenennen oder neu vergeben. Präfix je Kategorie, s. unten.
     cat  eine der Kategorien unten (genau so geschrieben)
     q    die Frage, die vorgelesen wird
     a    die wahre Antwort, 1–2 Sätze
     src  Quelle (URL), die die Antwort belegt. Leer = noch nicht belegt.

   Kategorien und id-Präfixe:
     w  Seltenes Wort        g  Geschichte        e  Ereignis
     b  Brauch               p  Vergessener Beruf f  Fachbegriff
     x  Erfindung (nur ca. 10–12 insgesamt, als Warum-Frage)

   Format: Schlüssel und Texte in doppelten Anführungszeichen, damit
   tests/check_terms.py die Datei als JSON prüfen kann. Kein Komma nach
   dem letzten Eintrag.
   ===================================================================== */
window.TERMS = [
  {"id":"w1", "cat":"Seltenes Wort", "q":"Was ist ein Hagestolz?", "a":"Ein älterer, eingefleischter Junggeselle, der nie geheiratet hat.", "src":"https://de.wikipedia.org/wiki/Hagestolz"},
  {"id":"w2", "cat":"Seltenes Wort", "q":"Was ist ein Bramarbas?", "a":"Ein Prahler und Aufschneider.", "src":"https://de.wikipedia.org/wiki/Bramarbas"},
  {"id":"w3", "cat":"Seltenes Wort", "q":"Was ist ein Hasenbrot?", "a":"Ein Pausenbrot, das nicht gegessen wurde und abends wieder mit nach Hause kommt. Kindern erzählte man, ein Hase habe es gebracht.", "src":"https://de.wikipedia.org/wiki/Hasenbrot"},
  {"id":"w4", "cat":"Seltenes Wort", "q":"Was ist ein Kladderadatsch?", "a":"Ein großes Durcheinander oder ein krachender Zusammenbruch.", "src":"https://www.duden.de/rechtschreibung/Kladderadatsch"},
  {"id":"g1", "cat":"Geschichte", "q":"Wofür mussten Männer in Russland unter Peter dem Großen eine Steuer zahlen?", "a":"Fürs Tragen eines Bartes. Wer zahlte, bekam eine Bartmarke als Quittung.", "src":"https://en.wikipedia.org/wiki/Beard_tax"},
  {"id":"g2", "cat":"Geschichte", "q":"Wogegen führte die australische Armee 1932 einen Krieg?", "a":"Gegen Emus. Soldaten mit Maschinengewehren sollten Zehntausende Emus von den Feldern in Westaustralien vertreiben, und sie scheiterten.", "src":"https://en.wikipedia.org/wiki/Emu_War"},
  {"id":"g3", "cat":"Geschichte", "q":"Warum wurde 1940 in Deutschland die Fanta erfunden?", "a":"Weil im Krieg kein Coca-Cola-Sirup mehr aus den USA kam. Die deutsche Coca-Cola-Firma brauchte ein Ersatzgetränk.", "src":"https://de.wikipedia.org/wiki/Fanta"},
  {"id":"e1", "cat":"Ereignis", "q":"Was geschah am 17. Oktober 1814 in London?", "a":"In einer Brauerei platzte ein riesiges Bierfass, und eine Flutwelle aus Bier überschwemmte die Straßen im Viertel St Giles.", "src":"https://en.wikipedia.org/wiki/London_Beer_Flood"},
  {"id":"e2", "cat":"Ereignis", "q":"Was geschah am 15. Januar 1919 in Boston?", "a":"Ein Tank mit Melasse platzte, und eine klebrige Sirupwelle rollte durch die Straßen des North End.", "src":"https://en.wikipedia.org/wiki/Great_Molasses_Flood"},
  {"id":"e3", "cat":"Ereignis", "q":"Was geschah im Sommer 1518 in Straßburg?", "a":"Eine Frau begann auf der Straße zu tanzen und hörte tagelang nicht auf. Dutzende Menschen schlossen sich an – die sogenannte Tanzwut.", "src":"https://en.wikipedia.org/wiki/Dancing_plague_of_1518"},
  {"id":"e4", "cat":"Ereignis", "q":"Was zeigte die BBC am 1. April 1957 in einer Nachrichtensendung?", "a":"Einen Bericht über Schweizer Bauern, die Spaghetti von Bäumen ernten. Viele Zuschauer riefen an und wollten wissen, wo man so einen Baum bekommt.", "src":"https://en.wikipedia.org/wiki/Spaghetti-tree_hoax"},
  {"id":"e5", "cat":"Ereignis", "q":"Was war der „Große Gestank“ im Sommer 1858?", "a":"Die Themse stank in der Hitze so stark nach Abwasser, dass das britische Parlament kaum noch tagen konnte. Danach wurde Londons Kanalisation gebaut.", "src":"https://en.wikipedia.org/wiki/Great_Stink"},
  {"id":"b1", "cat":"Brauch", "q":"Was müssen unverheiratete Männer in Norddeutschland an ihrem 30. Geburtstag tun?", "a":"Die Treppe vor dem Rathaus fegen, bis eine Jungfrau sie freiküsst. Frauen müssen stattdessen Türklinken putzen.", "src":""},
  {"id":"b2", "cat":"Brauch", "q":"Was schauen in Schweden an Heiligabend um 15 Uhr Millionen Menschen im Fernsehen?", "a":"Einen Zusammenschnitt alter Disney-Cartoons mit Donald Duck, „Kalle Anka“. Seit den 1960ern jedes Jahr.", "src":"https://en.wikipedia.org/wiki/From_All_of_Us_to_All_of_You"},
  {"id":"b3", "cat":"Brauch", "q":"Was ist der Caga Tió in Katalonien?", "a":"Ein Holzstamm mit Gesicht, den Kinder an Weihnachten mit Stöcken schlagen, damit er Süßigkeiten „ausscheidet“.", "src":"https://en.wikipedia.org/wiki/Ti%C3%B3_de_Nadal"},
  {"id":"p1", "cat":"Vergessener Beruf", "q":"Was machte ein Abtrittanbieter?", "a":"Er lief mit Eimern und einem großen Umhang durch die Stadt. Gegen Geld konnte man sich unter dem Umhang erleichtern.", "src":"https://de.wikipedia.org/wiki/Abtrittanbieter"},
  {"id":"p2", "cat":"Vergessener Beruf", "q":"Was war die Aufgabe eines „Knocker-up“ in englischen Industriestädten?", "a":"Er weckte Arbeiter für die Frühschicht, indem er mit einem langen Stock ans Fenster klopfte oder Erbsen dagegen pustete.", "src":"https://en.wikipedia.org/wiki/Knocker-up"},
  {"id":"f1", "cat":"Fachbegriff", "q":"Was ist ein Borborygmus?", "a":"Das Knurren und Gluckern von Magen und Darm.", "src":"https://en.wikipedia.org/wiki/Borborygmus"},
  {"id":"f2", "cat":"Fachbegriff", "q":"Was ist Petrichor?", "a":"Der typische Geruch, wenn Regen auf trockene Erde fällt.", "src":"https://en.wikipedia.org/wiki/Petrichor"},
  {"id":"f3", "cat":"Fachbegriff", "q":"Was ist das Philtrum?", "a":"Die kleine Rinne zwischen Nase und Oberlippe.", "src":"https://de.wikipedia.org/wiki/Philtrum"},
  {"id":"x1", "cat":"Erfindung", "q":"Warum hingen in den 1930ern in London Drahtkäfige vor manchen Wohnungsfenstern?", "a":"Darin wurden Babys an die frische Luft gestellt. Der „Babykäfig“ war in den 1920ern patentiert worden.", "src":"https://en.wikipedia.org/wiki/Baby_cage"}
];
