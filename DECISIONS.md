# Qərar jurnalı

1. **Boş customer.email dəyərləri**
   - Seçim: Müştəri sətrini silmək əvəzinə dəyişmədən saxlamaq.
   - Rədd edilən alternativ: Boş email olan müştəriləri silmək.
   - Səbəb: 81 sətrin silinməsi sifarişlərin və city analizinin nəticəsini yararsız dəyişə bilər; email bu tapşırığın analitik açarlarından deyil.

2. **Amount = N/A dəyərləri**
   - Seçim: Sifariş sətrini silmək.
   - Rədd edilən alternativ: Median və ya sıfırla doldurmaq.
   - Səbəb: 209 real "N/A" sətri var və uydurma məbləğlə gəliri təhrif etmək olmaz.

3. **Mənfi və həddindən böyük məbləğlər**
   - Seçim: Mənfi dəyərləri və medianın 20 dəfəsindən böyük dəyərləri silmək.
   - Rədd edilən alternativ: Mənfi və böyük dəyərləri olduğu kimi saxlamaq və ya winsorization etmək.
   - Səbəb: Mənfi məbləğ biznes baxımından qeyri-mümkündür. Bu datanın medianı üçün 662.80 limitindən yuxarı 146 sətir ekstremdir; onları gəlinin gəlirinə daxil etmək 2027 generator anomaliyaları ilə nəticəni təhrif edər.

4. **Təkərli müştəri və sifariş sətrləri**
   - Seçim: Tam dublikatları silmək.
   - Rədd edilən alternativ: Dublikatları saxlamaq.
   - Səbəb: Müştəri cədvəlində 27 və sifariş cədvəlində 381 tam dublikat var; bunları saxlamaq pivot və sifariş sayını şişirdər.

5. **Müştəri cədvəlində tapılmayan sifarişlər**
   - Seçim: validate və indicator ilə many_to_one left merge etmək, sonra city/analitik səhvlərə səbəb olan 805 left_only sətri atmaq.
   - Rədd edilən alternativ: Naməlum müştəriləri "Unknown" şəhəri ilə saxlamaq.
   - Səbəb: Şəhər məlum olmadığına görə uydurma city əlavə etmək olmaz.

6. **Gələcək tarixli 2027 sifarişləri**
   - Seçim: 2027-01-01 və sonrakı tarixləri silmək.
   - Rədd edilən alternativ: Tarixləri 2026 ilə əvəzlə əvəz etmək.
   - Səbəb: Dataset 2026 analitik dövrü üçün nəzərdə tutulub; 127 gələcək tarixli sətri başqa ilə köçürmək məlumatı saxtalaşdırardı.
