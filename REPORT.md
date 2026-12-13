# Hesabat

**Tələbə ID:** 2026201156

## Əsas nəticələr

- Başlanğıc sifariş sayı: **61,537**
- Başlanğıc müştəri sayı: **2,183**
- Sonuç müştərisi olan sifariş sayı: **59,557**
- Müştərisi tapılmayan sifariş sayı: **805**
- Müştəri və sifariş təkrarı: müştərilərdə **27**, sifarişlərdə **381** tam dublikat.
- Birinci və ikinci sifariş arasındakı median fasilə: **8.5 gün**
- Gəlirin ən çox olduğu şəhər və ay: **Lənkəran, 2026-02**, gəlir **33,357.97**
- Extrem limit: median məbləğin **20 dəfəsi**, yəni **662.80**

## Təmizləmə və atılan sətrlər

- 27 müştəri dublikatı tam eyni customer_id/city/email/phone sətri təkrarına görə atıldı.
- 381 sifariş dublikatı tam eyni bütün sütunlar sətri təkrarına görə atıldı.
- 127 tarix sətri 2027-ci ilə aid gələcək tarix və ya parse edilə bilməyən tarixə görə atıldı.
- 208 sifariş `N/A` və ya sayısal olmayan `amount` dəyərinə görə atıldı.
- 313 sifariş mənfi məbləğə görə atıldı.
- 146 sifariş 662.80-dən böyük məbləğə görə atıldı.
- 805 sifariş müştəri cədvəlinin customer_id siyahısında olmadığı üçün atıldı.

## Outlier siyasəti

Mənfi məbləğləri və medianın 20 dəfəsindən (662.80) böyük məbləğləri silirik. Bu, generatorun 500 qat artım və mənfi məbləğ anomaliyalarını ayırır. Normal yüksək məbləğləri olduğu kimi saxladım; bütün qiymətləri medianla əvəzləməmişəm, çünki gəlir hesabını dəyişmək məqbul deyil.

## Pandas və Polars

- pandas city × ay pivotun üç ölçmə ortalaması: **0.10636 saniyə**
- Polars lazy city × ay pivotun üç ölçmə ortalaması: **0.02784 saniyə**
- Polars, pandasdan təxminən **3.82 dəfə sürətli** oldu.
- Pivot nəticələri pandas və Polars arasında **bərabər** oldu.
- Optimallaşdırılmış Polars planında CSV/NDJSON oxuması, məbləğ və tarix filtirləri, customer join və month/city aggregate əvvəl sırada birləşdirildi.

## Maraqlı tapıntılar

1. `head()` yox, `sample(15, random_state=1)` istifadə edərkən və random nümunədən sonra da bütün sətrin ortasında anomaliyanın gizlənməsi barədə **profilingə ehtiyac olduğunu öyrəndim**.
2. Şəhər üçün NFC/whitespace və Bakı, Gəncə, Sumqayıt, Lənkəran aliaslarını birləşdirmək city pivotunun səhhətini daha yaxşı təmin etdi.
