"""Apply the reviewed Azerbaijani terminology and editorial style."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
p = ROOT / 'manual-az.json'
d = json.loads(p.read_text(encoding='utf-8'))
d['intro'] = 'Bu bələdçidə Birİnci saytında hekayələrin axtarılması və oxunması, illüstrasiyalara baxılması, müxtəlif dillərdəki mətnlərin müqayisəsi və rəy göndərilməsi izah olunur. Bələdçiyə kompüter və telefondan istifadə qaydaları, ekran şəkilləri və qısa yaddaş vərəqi daxildir. Hekayələri oxumaq üçün qeydiyyatdan keçmək tələb olunmur. iPad və Android planşetlərində oflayn versiyanın quraşdırılması, dil paketlərinin yüklənməsi və Windows ilə macOS sistemlərində USB daşıyıcısından istifadə qaydaları da burada açıqlanır.'
d['scope'] = 'Bu bələdçi saytın istifadəçilərə açıq olan hekayə səhifələrini əhatə edir. Hazırda hekayələrin səsləndirilməsi və istifadəçi hesabının yaradılması nəzərdə tutulmayıb. Kəşf və ixtiralar bölməsi saytın yayımlanan versiyasına daxil deyil.'
titles = {
 'home':'Saytda bölmələrə keçid və dilin seçilməsi',
 'category':'Hekayələrin seçilməsi və filtrlənməsi',
 'search':'Səhifədə və bütün saytda axtarışın aparılması',
 'story':'Hekayələrin mətni və illüstrasiyaları',
 'reading':'Mətnin və şəkillərin böyüdülməsi',
 'comparison':'Hekayələrin müxtəlif dillərdə müqayisəsi',
 'languages':'İstifadəçi seçimlərinin yadda saxlanması',
 'mobile':'Saytdan telefonda və klaviatura vasitəsilə istifadə',
 'feedback':'Rəylərin və düzəliş təkliflərinin göndərilməsi',
 'attachment':'Faylın əlavə edilməsi və göndərilmənin təsdiqi',
 'offline-install':'Oflayn versiyanın planşetdə quraşdırılması',
 'offline-test':'Hekayələrin və illüstrasiyaların internetsiz açılmasının yoxlanması',
 'offline-usb':'USB daşıyıcısından istifadə və yüklənmiş məzmunun idarə edilməsi',
 'help':'Bələdçidən istifadə',
}
edits = {
 'home': {
 0:'Sayta https://birinci.cloud ünvanından daxil olun. Birİnci loqosuna basdıqda saytın giriş səhifəsi açılır. Əsas menyuda «Ədəbiyyat və incəsənət», «Haqqımızda», «Rəy və təklif», «Saytın xəritəsi» və «Bələdçi» keçidləri yerləşir. «Haqqımızda» menyusundan saytın məramı və hüquqi məlumatlarla tanış ola bilərsiniz. «Bələdçi» düyməsi seçdiyiniz dildə sayt bələdçisini açır.',
 1:'Saytın yuxarı sağ hissəsindəki dil düyməsinə basaraq istədiyiniz dili seçin: AZ — Azərbaycan, DE — Deutsch, EN — English, KY — Кыргызча, RU — Русский. Dil kodları latın əlifbası sırası ilə düzülüb. Açıq olan səhifənin və ya hekayənin seçdiyiniz dildə qarşılığı varsa, həmin məzmuna keçəcəksiniz.',
 2:'Əsas menyunun altındakı keçidlər vasitəsilə ana səhifəyə və aid olduğunuz bölməyə qayıda bilərsiniz. Sağ aşağı küncdəki oxlar səhifənin əvvəlinə və sonuna keçmək üçündür. Səhifənin aşağı hissəsində əlaqə, rəy, hüquqi məlumat və sayt xəritəsi keçidləri yerləşir. QR-kodu skan edərək saytı başqa cihazda aça bilərsiniz.',
 3:'Keçidlər və düymələr arasında hərəkət etmək üçün Tab düyməsindən istifadə edin. «Məzmuna keç» keçidi seçildikdə Enter düyməsini basaraq əsas məzmuna keçin. Seçilmiş düyməni Enter və ya boşluq düyməsi ilə aktivləşdirə bilərsiniz.'},
 'category': {
 0:'«Təsnifatlı» görünüşdə hekayələr mövzular üzrə vərəqlərdə təqdim olunur. Hər vərəqdə kateqoriyanın adı, qısa təsviri və hekayələrin sayı göstərilir. Kateqoriyanı açmaq üçün müvafiq mövzunu seçin. «Ardıcıl» görünüşdə isə hekayələr oxumaq üçün vahid siyahıda göstərilir.',
 1:'Soldakı «Hekayələr» panelində başlığa basaraq həmin hekayəyə keçin. Hekayənin qısa təqdimat vərəqini seçdikdə də müvafiq mətn siyahıda açılır. Başlıqların yanındakı rəqəmlər həmin səhifədəki hekayələrin sayını göstərir və məzmun yeniləndikcə dəyişə bilər.',
 2:'«Müəllif» siyahısından istədiyiniz müəllifi seçin. Müəllif seçimini ləğv etmək üçün «Bütün müəlliflər» seçin. Kateqoriya seçimi olan səhifələrdə mövzunu da dəyişə bilərsiniz. Axtarış sahəsinin yanındakı × düyməsi («Filtri təmizlə») yalnız axtarış mətnini silir; müəllif və kateqoriya seçimlərini dəyişmir.',
 3:'Siyahının alətlər panelindəki düymələr səhifədəki hekayələrin mətn və şəkillərini göstərmək və ya gizlətmək üçündür. Hekayənin daxilindəki düymələr isə yalnız həmin hekayəyə təsir edir. Hekayələri təsadüfi ardıcıllıqla göstərmək və ya hamısını birdən açmaq üçün ayrıca düymə yoxdur.'},
 'search': {2:'Axtarış nəticəsini seçdikdə hekayənin yerləşdiyi səhifə açılır. Nəticə başqa dildədirsə, həmin dildəki səhifəyə keçəcəksiniz. Axtarış pəncərəsini bağlamaq üçün × işarəsinə, Esc düyməsinə və ya pəncərədən kənardakı tünd sahəyə basın.',3:'Sayt xəritəsindəki axtarış sahəsi yalnız həmin səhifədəki bölmə və hekayə keçidlərini filtrləyir. Bütün saytda axtarış aparmaq üçün yuxarıdakı ümumi axtarışdan istifadə edin.'},
 'story': {1:'İllüstrasiyanı gizlətmək üçün «Şəkli gizlət», yenidən göstərmək üçün «Şəkli göstər» düyməsini seçin. Mətnin göstərilməsi və gizlədilməsi üçün ayrıca düymələr var. Mətnlə şəkli eyni vaxtda gizlətmək mümkün deyil: onlardan ən azı biri görünməlidir. Telefonda mətn düymələri göstərilməsə də, mətn oxumaq üçün açıq qalır.',2:'Müəllif və mənbə haqqında məlumat verilibsə, həmin məlumatı hekayənin yanında görə bilərsiniz. Eyni ümumi mənbə qeydi bütün hekayələrin altında təkrarlanmır. Redaktə və süni intellektlə hazırlanmış illüstrasiyalar haqqında ümumi qeyd giriş hissəsində verilə bilər. Bu qeyd ayrı-ayrı hekayələrin müəllifi və mənbəyi haqqında məlumatı əvəz etmir.'},
 'reading': {0:'Hekayənin başlığına basaraq geniş oxu pəncərəsini açın. Burada mətn, ibrət hissəsi, həmçinin varsa, müəllif və mənbə haqqında məlumat göstərilir. Mətn uzundursa, pəncərənin daxilində aşağıya doğru hərəkət edərək oxuyun. İllüstrasiya mətndən əvvəl yerləşirsə, mətni görmək üçün aşağı keçin. Başlığın yanındakı kürə nişanı isə hekayəni müxtəlif dillərdə müqayisə etmək üçündür.',1:'İllüstrasiyanın üzərinə basdıqda şəkil ayrıca pəncərədə böyüdülür. Şəkil gizlidirsə, əvvəlcə göstərmə düyməsi ilə onu açın. Böyüdülmüş şəkildə başlığı və ibrət hissəsini oxumaq daha rahatdır.',3:'Dinlə düyməsi ilə hekayəni səsləndirin. Hazır MP3 olduqda mini pleyer açılır; əks halda brauzerin nitq sintezi istifadə olunur.'},
 'comparison': {2:'< və > düymələri əvvəlki və növbəti, << və >> düymələri isə birinci və son hekayəni açır. Nömrə sahəsində açıq olan hekayənin sıra nömrəsi və hekayələrin ümumi sayı göstərilir. Başqa hekayəyə keçmək üçün onun sıra nömrəsini yazıb Enter düyməsini basın. Bu nömrə hekayənin siyahıdakı yerini göstərir və onun daimi kodu deyil.'},
 'languages': {1:'Müqayisə pəncərəsində seçdiyiniz dillər və şəkillərin göstərilib-göstərilməməsi yadda saxlanılır. Mətnin gizlədilməsi isə daimi seçim kimi saxlanmır. Axtarış sözləri və bütün filtr seçimləri növbəti dəfə səhifəni açdıqda bərpa olunmaya bilər.',3:'Şəkillər görünmürsə, əvvəlcə göstərmə düyməsini yoxlayın. Sayta ilk dəfə daxil olduqda şəkillər açıq olur, lakin əvvəlki gizlətmə seçiminiz yadda saxlanmış ola bilər. Səhifə gözlədiyiniz kimi görünmürsə, mətn və şəkil düymələrini, həmçinin aktiv filtrləri yoxlayıb səhifəni yeniləyin.'},
 'mobile': {0:'Dar ekranda əsas menyunu açmaq üçün üç üfüqi xətlə göstərilən «Menyunu aç» düyməsinə basın. Sonra istədiyiniz bölməni seçin. Menyunu «Menyunu bağla» düyməsi ilə bağlaya bilərsiniz. Dil seçimi və axtarış saytın yuxarı hissəsində qalır; axtarış düyməsi yalnız lupa nişanı ilə göstərilə bilər.'},
 'feedback': {1:'«Rəy növü» siyahısından müraciətinizə uyğun bəndi seçin: ümumi rəy, təklif, texniki problem, məzmun düzəlişi və ya digər. Mövzunu qısa ifadə edin. Mətnə düzəliş təklif edirsinizsə, hekayənin dilini, adını, dəyişdirilməsini istədiyiniz ifadəni və təklif etdiyiniz variantı göstərin.',2:'Texniki problem barədə yazarkən hansı addımları yerinə yetirdiyinizi, hansı nəticəni gözlədiyinizi və əslində nə baş verdiyini izah edin. İstifadə etdiyiniz cihazı və brauzeri də qeyd edin. «Əlaqəli səhifənin ünvanı» sahəsinə problem olan səhifənin tam ünvanını yazın. Həmin səhifədəki rəy keçidindən istifadə etdikdə bu sahə avtomatik doldurulur.',3:'Ad üçün 120, e-poçt ünvanı və mövzu üçün ayrı-ayrılıqda 200, mesaj üçün 5000, səhifə ünvanı üçün isə 500 simvol nəzərdə tutulub. İzahınız bu həddi aşırsa, onu qısaldın və ya əlavə fayl kimi göndərin. Göndərmə qaydası növbəti bölmədə izah olunur.'},
 'attachment': {0:'Lazım gələrsə, «Fayl seçin» düyməsi ilə ekran şəkli və ya PDF sənədi əlavə edin. JPG, PNG, WEBP, GIF və PDF formatları qəbul olunur; faylın həcmi 5 MB-dan çox olmamalıdır. Seçilmiş faylın adını yoxlayın. «Əvəz et» düyməsi ilə başqa fayl seçə, «Sil» düyməsi ilə isə əlavə etdiyiniz faylı silə bilərsiniz.',1:'Məxfilik bildirişini oxuyun. Mesajınızdan necə istifadə olunacağını başa düşdüyünüzü təsdiqləmək üçün müvafiq xananı işarələyin. Sonra «Rəyi göndər» düyməsinə basın və təsdiq bildirişini gözləyin.',3:'Sahələrdən biri və ya əlavə etdiyiniz faylla bağlı xəta göstərilirsə, onu düzəldib yenidən cəhd edin. Bağlantı və ya server xətası baş verdikdə mesajın göndərildiyinə əmin olmaq mümkün deyil; mətnin surətini saxlayın. Problem davam edərsə, info@birinci.cloud ünvanına yaza bilərsiniz.'},
 'footer': {0:'Hekayənin seçilməsi: mövzu vərəqi → kateqoriya → «Hekayələr» siyahısı. Hekayənin axtarılması: səhifədəki axtarış sahəsi və ya saytın yuxarı hissəsindəki ümumi axtarış. Axtarış mətninin silinməsi: axtarış sahəsinin yanındakı ×. Müəllif seçiminin ləğvi: «Bütün müəlliflər».',1:'Mətnin oxunması: hekayənin başlığı → geniş oxu pəncərəsi. Şəklin böyüdülməsi: illüstrasiyanın üzərinə basılması. Dillərin müqayisəsi: kürə nişanı → dillərin seçilməsi → lazım olduqda şəkillərin açılması. Pəncərənin bağlanması: × və ya Esc.',2:'Dilin dəyişdirilməsi: yuxarıdakı dil düyməsi → AZ / DE / EN / KY / RU. Hekayənin paylaşılması: # işarəsindən sonrakı hissə də daxil olmaqla tam ünvanın kopyalanması. Rəyin göndərilməsi: «Rəy və təklif» → tələb olunan sahələrin doldurulması → məxfilik bildirişinin oxunduğunun təsdiqi → göndərmə.'},
 'offline-install': {0:'Birİnci Offline saytın internet olmadan istifadə üçün hazırlanmış ayrıca versiyasıdır: https://birinci.cloud/offline/. Onu sabit Wi-Fi bağlantısı ilə quraşdırın, sonra tətbiqi açaraq istədiyiniz dil paketlərini yükləyin. Tətbiqin işarəsini ana ekrana əlavə etmək hekayələri və şəkilləri avtomatik saxlamır. Hesab yaratmağa, App Store və ya Play Store-dan proqram yükləməyə ehtiyac yoxdur.'},
 'offline-download': {0:'Dil paketləri: AZ — Azərbaycan, DE — Deutsch, EN — English, KY — Кыргызча və RU — Русский. İnternetə qoşulduqdan sonra paketləri bir-bir yükləyin. Planşetin yaddaş ayarlarından boş yeri yoxlayın. Beş dilin hamısını illüstrasiyalarla yükləmək üçün təxminən 3 GB boş yer ayırmağınız məsləhətdir. Brauzerin saxlama limiti ayrıca məhdudiyyət yarada bilər.',2:'2. Download düyməsinə toxunun. İlk yükləmə zamanı tətbiqin işləməsi üçün lazım olan ümumi fayllar da saxlanılır; onların həcmi hazırda təxminən 29,5 MB-dır. Hər dil üzrə mətnlər təxminən 2–3 MB, illüstrasiyalar isə 131–458 MB yer tutur. Dəqiq həcmi dil vərəqlərində yoxlayın. Yükləmə başa çatanadək tətbiqi açıq saxlayın və ekranın sönməsinə imkan verməyin.'},
 'offline-test': {0:'Əvvəlcə yükləmələrin və faylların yoxlanmasının başa çatmasını gözləyin. Sonra tətbiqdə əvvəllər açmadığınız bir neçə hekayəni internet olmadan açmağa çalışın. Yalnız əvvəlcədən açıq qalmış səhifəyə baxmaq tətbiqin oflayn işlədiyini yoxlamaq üçün kifayət deyil.',5:'Tətbiq yenidən açılır, mətnlər və şəkillər görünür, axtarış və oxu funksiyaları internet olmadan işləyirsə, yoxlama uğurla başa çatıb. Hər hansı paket açılmırsa, internetə qoşulub onu bərpa edin, sonra yoxlamanı təkrarlayın. İşiniz bitdikdə internet bağlantısını yenidən aktivləşdirin. Rəy göndərilməsi, kənar saytların açılması və yeniləmələrin yüklənməsi üçün internet lazımdır.'},
 'help': {0:'Seçdiyiniz dildə sayt bələdçisini açmaq üçün əsas menyunun sonundakı «Bələdçi» düyməsinə basın. Burada hekayələrin oxunması, illüstrasiyalara baxılması, müxtəlif dillərdəki mətnlərin müqayisəsi, rəy göndərilməsi və oflayn versiyadan istifadə qaydaları izah olunur. Telefon və ya dar ekranlı planşetdə əvvəlcə üç üfüqi xətlə göstərilən menyu düyməsinə basın, sonra «Bələdçi» seçin.',1:'Lazım olan izahı tapmaq üçün səhifənin yuxarı hissəsindəki axtarış sahəsinə söz və ya ifadə yazın. Mövzu siyahısından seçim etdikdə yalnız həmin mövzuya aid bölmələr göstərilir. Axtarış və mövzu filtrindən eyni vaxtda istifadə edə bilərsiniz. Bütün bölmələri yenidən görmək üçün axtarış sahəsini təmizləyin və «Bütün mövzular» seçin.',2:'İstədiyiniz bölməyə keçmək üçün «Mündəricat» panelində onun başlığına basın. Geniş ekranda səhifəni aşağıya doğru hərəkət etdirdikdə bu panel axtarış sahəsinin altında görünür və oxuduğunuz bölmə seçilmiş şəkildə göstərilir. Dar ekranda «Mündəricat» panelini lazım olduqda açın. Bölmənin mətnini gizlətmək və ya yenidən göstərmək üçün həmin bölmənin başlığına basın.',3:'Ekran şəklini böyütmək üçün üzərinə basın. Açılan pəncərəni × işarəsi və ya Esc düyməsi ilə bağlayın. «Bölməyə keçid» seçimi həmin izaha birbaşa keçid verir. Səhifədəki oxlarla əvvələ və sona keçə bilərsiniz. Bələdçini başqa dildə açmaq üçün dil düyməsindən, hekayələrə qayıtmaq üçün isə əsas menyudan istifadə edin.'}
}
replacements = {
 'kartlarındakı':'vərəqlərindəki','Kartlardakı':'Vərəqlərdəki','kartlardakı':'vərəqlərdəki',
 'kartlarını':'vərəqlərini','kartları':'vərəqləri','kartında':'vərəqində','kartını':'vərəqini','kartı':'vərəqi','kartda':'vərəqdə',
 'Latin əlifbasına':'latın əlifbasına','müəllif krediti':'müəllif haqqında məlumat',
 'şəkil idarələri':'şəkillərin göstərilməsi və gizlədilməsi düymələri',
 'adi vərəqdə':'adi brauzer vərəqində','ortaq oxu vasitələri':'ümumi proqram faylları',
 'ortaq vasitələr':'ümumi proqram faylları','başladıcılar':'işəsalma proqramları','Başladıcıların':'İşəsalma proqramlarının',
 'Tətbiq dəyişdiricisində':'Açıq tətbiqlər siyahısında','internet sönülü halda':'internet bağlantısı olmadan',
 'oflayn nəşr':'oflayn versiya','Oflayn nəşr':'Oflayn versiya','Offline nəşrini':'Offline versiyasını',
 'ekranı oyaq saxlayın':'ekranın sönməsinə imkan verməyin','üst sağdakı':'yuxarı sağ küncdəki',
 'Altlıqda':'Səhifənin aşağı hissəsində','altlıqda':'səhifənin aşağı hissəsində',
 'etibarlı sıra nömrəsini':'siyahıdakı sıra nömrəsini','süzmək':'filtrləmək','süzür':'filtrləyir',
}
def polish(text):
 for a,b in replacements.items(): text=text.replace(a,b)
 return text.replace('“','«').replace('”','»')
for s in d['sections']:
 key=s.get('id') or s['shot']
 s['title']=titles.get(key,s['title'])
 for i,text in edits.get(key,{}).items(): s['paras'][i]=text
 for k,v in s.items():
  if isinstance(v,str):s[k]=polish(v)
  elif isinstance(v,list):s[k]=[polish(t) for t in v]
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Reviewed Azerbaijani headings, prose and terminology in 17 sections.')
