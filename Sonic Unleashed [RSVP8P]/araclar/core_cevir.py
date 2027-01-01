from yama_uret import *
def translate(s):
 t=norm(s).replace('\n',' ').replace('  ',' ')
 t=re.sub(' +',' ',t)
 if not t or t in ('-','test','ENG','????????????'):return s
 d=dict(x.split('|',1) for x in '''Retry ?|Tekrar dene?
Return to the title screen?|Başlık ekranına dön?
Continue playing?|Oynamaya devam et?
Play using this data?|Bu kayıtla oyna?
Create game data in this slot?|Bu yuvada kayıt oluştur?
Please choose a Mii or Icon'|Bir Mii veya simge seç.
Icon Name|Simge Adı
Use this Mii/icon?|Bu Mii/simge kullanılsın mı?
Are you sure you want to delete?|Silmek istediğine emin misin?
Copy data?|Verileri kopyala?
Use jumps to reach the goal ring!|Sıçrayarak hedef halkasına ulaş!
Use the Sonic Drift on turns!|Virajlarda Sonic Kayışını kullan!
Chain Homing Attack together!|Güdümlü Saldırıları zincirle!
Chain Homing Attacks together!|Güdümlü Saldırıları zincirle!
Blast off with Sonic Boost!|Sonic Hızlanışıyla fırla!
ゴールを目指せ|Hedefe doğru ilerle!
Slip under obstacles by sliding!|Kayarak engellerin altından geç!
Gather rings at top speed!|Son hızla halka topla!
Reach the goal unscathed!|Yara almadan hedefe ulaş!
Time Attack! Race for the goal!|Zamana Karşı! Hedefe koş!
Dash and jump!|Depar at ve sıçra!
Use those arms to get acrobatic!|Kollarınla akrobasi yap!
Rack up an attack combo!|Saldırı kombosu yap!
Grab something, then throw!|Bir şey tut ve fırlat!
Let fly the Were-Hammer!|Kurt Çekicini savur!
Act I: Moonlit Town|Bölüm I: Ay Işığında Kasaba
Act II: Moonsoaked Alleys|Bölüm II: Ay Işığında Sokaklar
Act III: Hill Beneath Starry Skies|Bölüm III: Yıldızlı Göğün Altındaki Tepe
Let 'em have it with the Beatdown!|Dayak saldırısıyla indir!
Preemptive strike! Were-Claw!|İlk vuruş! Kurt Pençesi!
Take flight with the Were-Wallop!|Kurt Yumruğuyla havalan!
Unleash the ultimate Earthshaker!|Nihai Yer Sarsıcı'yı kullan!
Be unstoppable in Unleashed Mode!|Serbest Modda durdurulamaz ol!
String along an even bigger combo!|Daha uzun bir kombo zincirle!
Dive bomb the enemy with a Stomp!|Ezme saldırısıyla düşmanı ez!
Don't break anything along the way!|Yolda hiçbir şeyi kırma!
Special Mission! Find the treasure!|Özel Görev! Hazineyi bul!
Break nothing en route to the goal!|Hedefe giderken hiçbir şeyi kırma!
Reach the goal ring without getting hit!|Darbe almadan hedef halkasına ulaş!
Battle Royale! Take on all comers!|Büyük Savaş! Herkese meydan oku!
Dodge on a dime with a Quick Step!|Hızlı Adımla bir anda sıyrıl!
Use the Wall Jump to get through!|Duvar Sıçrayışıyla ilerle!
Land a Lightspeed Dash!|Işık Hızı Deparı yap!
Head for the goal!|Hedefe doğru ilerle!
Act I: The Aurora Snowfields|Bölüm I: Kutup Işığı Karları
Act II: The Ice Floe|Bölüm II: Buz Kütlesi
Act III: The Temple of Ice|Bölüm III: Buz Tapınağı
Act I: Alleys of Spagonia|Bölüm I: Spagonia Sokakları
Act II: Jet Black Back Streets|Bölüm II: Kapkaranlık Sokaklar
Act III: The Great Aqueduct|Bölüm III: Büyük Su Kemeri
Act I: The Floating Shrine|Bölüm I: Yüzen Tapınak
Act II: Rising Dragon Falls|Bölüm II: Yükselen Ejder Şelalesi
Act III: Path to Darkness|Bölüm III: Karanlığa Giden Yol
Act I: The City of Sand|Bölüm I: Kum Şehri
Act II: Scorched Rock|Bölüm II: Yanık Kaya
Act III: Valley of Spirits|Bölüm III: Ruhlar Vadisi
Act IV: Altar of Oblivion|Bölüm IV: Unutuş Sunağı
Act I: Starry Night|Bölüm I: Yıldızlı Gece
Act II: Restless Coastside|Bölüm II: Huzursuz Kıyı
Act III: Deep Jungle|Bölüm III: Derin Orman
Act IV: Heavenly Ruins|Bölüm IV: Göksel Harabeler
Act I: Infiltration|Bölüm I: Sızma
Act II: Robot Factory|Bölüm II: Robot Fabrikası
Act III: Beyond the Factory|Bölüm III: Fabrikanın Ötesi
Act IV: To Zero Point|Bölüm IV: Sıfır Noktasına
Act V: Dark Gaia Cauldron|Bölüm V: Karanlık Gaia Kazanı
Use jumps to make your way to the goal ring!|Sıçrayarak hedef halkasına ulaş!
Use Sonic Drifts to breeze through the turns!|Virajları Sonic Kayışıyla rahatça geç!
Use Homing Attacks to reach the goal ring!|Güdümlü Saldırılarla hedef halkasına ulaş!
Use Sonic Boosts to scatter the enemies!|Sonic Hızlanışıyla düşmanları dağıt!
Use Slides to slip through the tight spots!|Dar alanlardan kayarak geç!
Reach the goal ring without taking damage!|Hasar almadan hedef halkasına ulaş!
Reach the goal ring within the time limit!|Süre dolmadan hedef halkasına ulaş!
Get the hang of jumping in Werehog form!|Kurt Sonic halindeyken sıçramayı öğren!
Brave an obstacle course as you learn your moves!|Hareketlerini öğrenirken engelli parkuru aş!
It's beat-'em-up time! Master those combos!|Dövüş vakti! Kombolarda ustalaş!
Grab 'n' throw to explore and fight better!|Daha iyi keşfetmek ve savaşmak için tut ve fırlat!
More beat-'em-up! Master the special attack!|Dövüşe devam! Özel saldırıda ustalaş!
Put your new ability to the test!|Yeni yeteneğini sına!
Use Stomps to clear a path!|Ezme saldırılarıyla yolunu aç!
Reach the goal ring, dodging the ice as you go!|Buzlardan sıyrılarak hedef halkasına ulaş!
Find the hidden treasure item!|Gizli hazineyi bul!
Reach the goal ring without breaking obstacles!|Engelleri kırmadan hedef halkasına ulaş!
Reach the goal with only a small amount of health!|Az canla hedefe ulaş!
Defeat the entire horde of enemies!|Bütün düşman sürüsünü yen!
Use Quick Steps to dodge the attacks!|Hızlı Adımlarla saldırılardan sıyrıl!
Use Wall Jumps to bound your way up the walls!|Duvar Sıçrayışlarıyla yukarı çık!
Reach the goal ring, dodging the jars as you go!|Küplerden sıyrılarak hedef halkasına ulaş!
Reach the goal ring without breaking anything!|Hiçbir şeyi kırmadan hedef halkasına ulaş!
Use Lightspeed Dashes to move from ring to ring!|Işık Hızı Deparıyla halkadan halkaya geç!
Head for the secret shrine the villagers are talking about.|Köylülerin sözünü ettiği gizli tapınağa git.
Night has fallen, and the villagers seem different than in the daytime. Try talking to them.|Gece oldu, köylüler gündüzden farklı görünüyor. Onlarla konuş.
Tails has headed for the entrance field. Catch up to him!|Tails giriş alanına gitti. Ona yetiş!
Arrived in Spagonia! Try asking around about the professor.|Spagonia'ya vardın! Profesörü etrafa sor.
Arrived in Mazuri! Search for the captured professor.|Mazuri'ye vardın! Esir tutulan profesörü ara.
On the world map screen, you can travel to different countries.|Dünya haritasından farklı ülkelere gidebilirsin.
Go after Eggman! First, collect information from the people of Mazuri.|Eggman'ın peşine düş! Önce Mazuri halkından bilgi topla.
Found a clue leading to the temple. Head for the entrance field!|Tapınağa götüren bir ipucu bulundu. Giriş alanına git!
Head to Mazuri to help the professor.|Profesöre yardım etmek için Mazuri'ye git.
Arrived in Shamar! Try asking around about the professor.|Shamar'a vardın! Profesörü etrafa sor.
Head to the lab to pay the professor a visit.|Profesörü ziyaret etmek için laboratuvara git.
Select a save slot.|Bir kayıt yuvası seç.
Create a new save data file.|Yeni bir kayıt dosyası oluştur.
Use this save data file?|Bu kayıt dosyası kullanılsın mı?
Select an icon.|Bir simge seç.
Delete a save data file.|Kayıt dosyasını sil.
Use this icon?|Bu simge kullanılsın mı?
Saving...|Kaydediliyor...
Deleting...|Siliniyor...
This icon will be replaced with a default if the corresponding Mii is deleted.|İlgili Mii silinirse bu simge varsayılan simgeyle değiştirilir.
Autosave is currently disabled.|Otomatik kayıt şu anda kapalı.
Accessing memory card (PS2)...|Bellek kartına (PS2) erişiliyor...
Autosave settings have been changed.|Otomatik kayıt ayarları değiştirildi.
Select a save file.|Bir kayıt dosyası seç.
Select a button to jump to the media viewer.|Medya görüntüleyicisine geçmek için bir düğme seç.
Select a country's button to jump to country information.|Ülke bilgilerini görmek için o ülkenin düğmesini seç.
Current controllers: Wii Remote + Nunchuk|Kumandalar: Wii Remote + Nunchuk
Current controller: Classic Controller|Kumanda: Classic Controller
Current controller: Nintendo GameCube Controller|Kumanda: Nintendo GameCube Controller
Now loading. Please wait.|Yükleniyor. Lütfen bekle.
Press "Continue" to continue playing.|Oynamaya devam etmek için "Devam" düğmesine bas.
You can now switch between night and day on this continent. Try talking to people at different times!|Artık bu kıtada geceyle gündüz arasında geçiş yapabilirsin. İnsanlarla farklı saatlerde konuş!
Obtained a 1-Up Item. Number of lives increased.|1 Can elde edildi. Can sayısı arttı.
Obtained a tablet fragment adorned with a red jewel.|Kırmızı mücevherle süslü bir tablet parçası bulundu.
Obtained a tablet fragment adorned with a blue jewel.|Mavi mücevherle süslü bir tablet parçası bulundu.'''.splitlines())
 if t in d:return textwrap_lines(d[t],s)
 m=re.fullmatch(r'(Save Data|Copy data to slot|Head for the goal ring) (\d+)\??',t)
 if m:return textwrap_lines({'Save Data':f'Kayıt {m[2]}','Copy data to slot':f'Verileri {m[2]}. yuvaya kopyala?','Head for the goal ring':f'{m[2]}. hedef halkasına git!'}[m[1]],s)
 m=re.fullmatch(r'There is already game data in this save slot\. Do you want to copy game data without the Mii or icon to slot (\d)\?',t)
 if m:return textwrap_lines(f"Bu kayıt yuvasında zaten oyun verisi var. Mii veya simge olmadan {m[1]}. yuvaya kopyalamak ister misin?",s)
 m=re.fullmatch(r'Collect (\d+) rings!',t)
 if m:return textwrap_lines(f'{m[1]} halka topla!',s)
 m=re.fullmatch(r'BOSS \[(.+)\]',t)
 if m:return textwrap_lines(f'PATRON [{m[1]}]',s)
 m=re.fullmatch(r'(.+) can now be selected\.',t)
 if m:return textwrap_lines(f'Artık {m[1]} seçilebilir.',s)
 ords={'first':'Birinci','second':'İkinci','third':'Üçüncü','fourth':'Dördüncü','fifth':'Beşinci','sixth':'Altıncı','seventh':'Yedinci'}
 m=re.fullmatch(r'The (\w+) continent has been restored\.',t)
 if m:return textwrap_lines(f'{ords[m[1]]} kıta onarıldı.',s)
 m=re.fullmatch(r"Obtained the (\w+) continent's (Sun|Moon|Planet) Tablet\.",t)
 if m:return textwrap_lines(f"{ords[m[1]]} kıtanın "+{'Sun':'Güneş','Moon':'Ay','Planet':'Gezegen'}[m[2]]+' Tableti bulundu.',s)
 m=re.fullmatch(r'Obtained Secret (Illustration|Soundtrack|Movie|Document) (\d+)\. Check it out later!',t)
 if m:return textwrap_lines(f"Gizli "+{'Illustration':'Çizim','Soundtrack':'Müzik','Movie':'Video','Document':'Belge'}[m[1]]+f" {m[2]} elde edildi. Daha sonra incele!",s)
 m=re.fullmatch(r'(Obtained Secret Mission (\d+)\.|A new mission has been added\.) G?Head to the (sun|moon) door at the (.+) Gaia Gate!',t)
 if m:return textwrap_lines((f'Gizli Görev {m[2]} bulundu.' if m[2] else 'Yeni görev eklendi.')+f" {m[4]} Gaia Kapısı'ndaki "+('güneş' if m[3]=='sun' else 'ay')+' kapısına git!',s)
 m=re.fullmatch(r"(Obtained Secret Mission (\d+)\.|A new mission has been added\.) Select it at the World Map in Eggmanland's stage menu\.",t)
 if m:return textwrap_lines((f'Gizli Görev {m[2]} bulundu.' if m[2] else 'Yeni görev eklendi.')+" Dünya Haritası'nda Eggmanland bölüm menüsünden seç.",s)
 m=re.fullmatch(r'Arrived in (.+)! Select (?:from the )?icons to visit different places\.',t)
 if m:return textwrap_lines(f"{m[1]} bölgesine vardın! Farklı yerleri ziyaret etmek için simgeleri seç.",s)
 m=re.fullmatch(r'Visit (.+), your next destinations?\.',t)
 if m:return textwrap_lines(f'Sıradaki hedef: {m[1].replace(" and "," ve ")}.',s)
 m=re.fullmatch(r'Head to (.+) to see the professor\.',t)
 if m:return textwrap_lines(f'Profesörü görmek için {m[1]} bölgesine git.',s)
 print('UNTRANSLATED',repr(s))
 return s
if __name__=='__main__':
 fields=['file','group_index','cell_index','group','cell','EN','ids','sha256','TR']
 target=B/'ceviri/core.csv';target.parent.mkdir(parents=True,exist_ok=True)
 assert not target.exists()
 with target.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(fields)
  for r in rows(DEFAULT):w.writerow([*r,translate(r[5])])

