"""Write data/data.json from the aggregates taken from the official sources, and check that they add up.

Foreign assistance: ForeignAssistance.gov summary files (country, USG sector, managing agency),
dataset last updated December 2, 2026. Obligations, in millions of dollars. "Constant" means constant
fiscal year 2025 dollars, as published in the dataset's constant_amount column.

Direct investment: Bureau of Economic Analysis, Direct Investment by Country and Industry, 2025
(released July 21, 2026), position on a historical-cost basis, millions of dollars.
Flows: World Bank, World Development Indicators (last updated November 11, 2026), billions of current dollars.
"""
import json
from pathlib import Path

# --- Foreign assistance obligations by fiscal year: [current, constant FY2025], US$ million -------------
obl = {1946:[3076,40638],1947:[6708,79924],1948:[3180,34611],1949:[8301,87399],1950:[5971,63760],1951:[7613,77121],1952:[6814,66364],1953:[4980,47635],1954:[4768,45070],1955:[4097,38450],1956:[4848,44357],1957:[4871,42954],1958:[4015,34363],1959:[5074,42777],1960:[5218,43393],1961:[5481,44967],1962:[6532,53051],1963:[6385,51237],1964:[5265,41757],1965:[5421,42261],1966:[6904,52678],1967:[6339,46945],1968:[6757,48342],1969:[6639,45425],1970:[6513,42311],1971:[7793,48166],1972:[8987,53022],1973:[9429,53328],1974:[8479,44767],1975:[6887,32950],1976:[7006,31341],1977:[7756,32353],1978:[8999,35177],1979:[13837,50040],1980:[9682,32204],1981:[10517,31860],1982:[12167,34460],1983:[13836,37552],1984:[14864,38944],1985:[18107,45905],1986:[15816,39214],1987:[13873,33645],1988:[13963,32799],1989:[14443,32611],1990:[16003,34858],1991:[16960,35667],1992:[15726,32265],1993:[16569,33215],1994:[16244,31867],1995:[15593,29956],1996:[14497,27336],1997:[13927,25803],1998:[14932,27323],1999:[18299,33074],2000:[17109,30293],2001:[16017,27688],2002:[19058,32435],2003:[29466,49204],2004:[32567,53084],2005:[35460,56094],2006:[37243,57061],2007:[39728,59237],2008:[46721,68247],2009:[46648,67451],2010:[48322,69271],2011:[49057,68941],2012:[49977,68983],2013:[45770,62050],2014:[43562,57998],2015:[49990,65875],2016:[49606,64850],2017:[48339,62144],2018:[47935,60286],2019:[48765,60229],2020:[52489,63986],2021:[53430,62989],2022:[78692,86645],2023:[100038,105279],2024:[85774,88034],2025:[48313,48313]}
# The dataset also carries a 1976 transition quarter (July-September 1976): 2,603 current, 11,306 constant. It is left out of the annual series.
# Disbursements, FY2001-FY2025: [current, constant]
dis = {2001:[15009,25946],2002:[18646,31733],2003:[23674,39531],2004:[26100,42543],2005:[32793,51875],2006:[32641,50010],2007:[34797,51884],2008:[42179,61613],2009:[44739,64691],2010:[41969,60165],2011:[47371,66572],2012:[46217,63793],2013:[46138,62549],2014:[41817,55675],2015:[48394,63771],2016:[46807,61191],2017:[45426,58399],2018:[46863,58938],2019:[46697,57675],2020:[47236,57582],2021:[49403,58242],2022:[74343,81857],2023:[80465,84680],2024:[71551,73436],2025:[47842,47842]}

# --- Obligations by region and fiscal year, constant FY2025 US$ million ----------------------------------
regions = ["Europe and Eurasia","East Asia and Oceania","South and Central Asia","Middle East and North Africa","Sub-Saharan Africa","Western Hemisphere","World"]
reg = {1946:[25626,3793,518,248,95,391,9966],1947:[63664,13940,0,279,20,330,1691],1948:[23217,8405,9,15,8,445,2512],1949:[71128,13579,5,0,2,276,2408],1950:[54834,6705,0,126,1,297,1797],1951:[63811,8033,1979,289,9,204,2797],1952:[52450,6830,629,1407,23,768,4257],1953:[30626,6806,1508,1450,247,1323,5675],1954:[21574,8257,1093,2079,285,685,11098],1955:[12833,15594,2500,2398,91,1107,3927],1956:[13795,18641,4113,2056,112,2322,3319],1957:[9946,17259,5658,3061,228,2862,3940],1958:[10784,10032,3980,4328,142,1809,3286],1959:[11941,12981,5832,3838,636,1916,5633],1960:[10770,13652,8674,4295,372,1883,3747],1961:[10219,12115,6183,5350,1818,4370,4912],1962:[7944,12892,10351,5374,2670,8081,5737],1963:[8212,11806,9404,5308,2196,7711,6600],1964:[5097,9233,8994,3411,1862,8685,4475],1965:[4848,10248,8592,3664,1710,7137,6062],1966:[5093,18099,8636,4562,2114,7775,6398],1967:[3605,16659,6405,3872,2147,5642,8614],1968:[2657,21776,7043,3001,1499,6011,6355],1969:[2826,23848,4378,2657,1781,3321,6614],1970:[2537,22273,4471,1232,1392,4116,6289],1971:[2711,27371,3708,5280,1572,3358,4166],1972:[3144,33198,3713,4123,1397,3387,4060],1973:[2485,32357,2760,3715,1296,2956,7760],1974:[1640,14876,1833,14540,1564,2533,7781],1975:[1211,8730,3821,6804,1586,2788,8011],1976:[1748,4602,2881,14510,1372,2644,3583],1977:[2542,3276,1984,13219,1744,1659,7929],1978:[3584,3179,2169,12836,2261,1810,9337],1979:[2507,2467,2042,28665,2061,1735,10563],1980:[2706,2273,1728,10961,2730,1727,10080],1981:[2754,1987,1803,12523,2726,2030,8037],1982:[3569,1726,1948,12957,2869,2716,8675],1983:[3876,1686,2773,14593,2605,3376,8642],1984:[4685,1915,2907,14685,2875,3387,8490],1985:[5157,2103,2935,16264,4102,5480,9864],1986:[3851,2094,2847,16270,2754,3782,7616],1987:[2091,1976,2651,13782,2367,4142,6637],1988:[2454,1497,2521,12921,2324,3455,7628],1989:[2243,1557,2502,12600,2396,3389,7923],1990:[2733,1750,1917,12756,2095,4767,8841],1991:[3732,1869,1074,13252,2746,3759,9234],1992:[3995,1153,878,11507,3118,3081,8532],1993:[6505,1004,1007,11437,2952,2635,7675],1994:[7998,674,1302,10199,2695,1748,7251],1995:[4985,1158,1086,10635,2421,1390,8282],1996:[4611,680,901,11045,2312,1342,6444],1997:[3647,1084,736,10623,2478,1764,5473],1998:[4308,905,846,10454,2827,1957,6027],1999:[6408,1493,1480,10637,3089,4134,5833],2000:[4613,1355,1022,12050,3585,4070,3597],2001:[3996,1207,1693,9136,4094,2706,4857],2002:[3870,1307,3607,10219,3860,3323,6248],2003:[10059,1362,3660,19961,5195,3955,5012],2004:[3801,1267,4760,23709,5812,3808,9927],2005:[4959,1485,5161,22923,8068,4141,9357],2006:[5227,1581,6964,22646,7510,5026,8107],2007:[4382,1654,9585,20112,11018,3345,9142],2008:[4228,2419,15432,20450,12782,3591,9345],2009:[3630,1534,15733,18485,13204,4153,10713],2010:[3763,1822,21041,12629,12103,6274,11640],2011:[3526,2538,22935,12695,10765,4129,12353],2012:[2497,1892,21235,12916,13306,3591,13547],2013:[2338,2617,15521,12434,12638,3005,13498],2014:[2236,2151,12103,10500,13539,3430,14040],2015:[2107,1803,14031,14060,15415,5226,13232],2016:[2043,2197,8827,16941,16500,2880,15461],2017:[2416,1814,9769,15051,16723,3426,12946],2018:[2406,2066,9725,16006,15409,3244,11430],2019:[2520,2702,8333,15008,16612,3896,11158],2020:[3020,2566,6746,15159,17669,3956,14870],2021:[2191,2551,3674,13127,16846,4039,20560],2022:[26600,2187,3338,12208,19719,4237,18357],2023:[54565,2235,4151,11177,16677,4030,12443],2024:[27494,5493,3730,14017,17805,4005,15490],2025:[18711,2143,870,7063,9345,1918,8263]}

# --- Obligations by US government category, FY2001-FY2025, constant FY2025 US$ million -------------------
cats = ["Peace and Security","Democracy, Human Rights, and Governance","Health","Education and Social Services","Economic Development","Environment","Humanitarian Assistance","Program Support","Multi-sector"]
cat = {2001:[8404,3301,2434,1929,2970,437,4692,1359,2162],2002:[10191,2185,3514,2518,5837,467,4109,1404,2210],2003:[13937,8768,4185,2613,8611,493,7727,1488,1382],2004:[13409,6830,6991,2732,12180,609,3725,1742,4866],2005:[16711,7256,7926,2683,10536,480,5849,1874,2778],2006:[23292,3510,7999,2904,9901,414,4822,1914,2306],2007:[23629,4143,8655,2728,9816,337,4753,2278,2899],2008:[27643,4711,10718,2903,10416,471,6568,2454,2364],2009:[26987,5835,11652,2905,6986,447,6964,2627,3048],2010:[25561,6646,11348,3277,6305,1218,7829,3606,3481],2011:[29582,5887,10922,2667,5829,1282,6282,3081,3407],2012:[27418,6158,13482,1923,5272,1301,6007,3502,3919],2013:[21718,3691,12722,1924,6352,1214,6644,3637,4148],2014:[17260,4266,13081,1884,4003,989,8216,3634,4666],2015:[22130,4561,12810,2033,5375,1046,9392,3955,4572],2016:[21268,1944,16070,1938,4866,2275,8967,3980,3541],2017:[18597,4136,12929,2170,3889,1728,11009,4612,3074],2018:[21143,4088,11597,1781,3915,602,10350,4067,2744],2019:[20119,3634,11114,1531,4727,502,11602,4385,2615],2020:[17068,4185,15622,1418,4851,503,13004,4198,3136],2021:[10659,2565,19006,1288,4323,348,17295,4962,2543],2022:[22908,2440,16739,1351,13791,1463,19397,4574,3983],2023:[44660,2785,10536,1577,21148,1600,15115,4880,2978],2024:[33143,2822,13565,1521,11229,463,15703,6314,3273],2025:[18709,727,8765,778,7174,142,5842,3571,2606]}

# --- Obligations by managing agency, FY2001-FY2025, constant FY2025 US$ million; last column is the total -
agencies = ["USAID","DOD","STATE","HHS","TREAS","MCC","DOE","ARMY","TOTAL"]
ag = {2001:[12016,7760,2913,166,1982,0,0,0,27688],2002:[15770,8492,3965,674,2049,0,0,0,32435],2003:[19793,18196,3892,1010,755,0,626,2741,49204],2004:[19760,9445,5660,2082,4400,13,854,8694,53084],2005:[18188,20382,7132,2711,1972,665,1976,1340,56094],2006:[15867,24517,6218,2496,1735,1519,1876,1039,57061],2007:[17557,20729,6879,2990,2203,2945,2687,1617,59237],2008:[20181,23664,8351,3943,1778,3874,2432,2179,68247],2009:[23706,21126,9620,3923,2368,1470,1084,1341,67451],2010:[25096,22007,9255,3895,3219,1252,1486,1008,69271],2011:[22367,26985,8400,3174,2858,816,2005,526,68941],2012:[25248,17648,15717,3150,3912,570,954,142,68983],2013:[23475,11860,14492,4134,3624,1512,1311,50,62050],2014:[23729,8493,15531,3458,3641,755,868,9,57998],2015:[25580,12130,18408,3478,3489,566,786,4,65875],2016:[25307,8092,19265,5517,2989,1259,700,6,64850],2017:[26423,9318,16946,3699,2374,1301,560,3,62144],2018:[25235,10060,17249,2648,1959,774,627,8,60286],2019:[26200,9315,17381,2861,1923,798,191,15,60229],2020:[31894,5825,19285,3365,2287,41,199,11,63986],2021:[35060,2807,18637,1813,2066,1237,49,0,62989],2022:[45708,9843,22276,2391,4140,469,180,0,86645],2023:[44670,33845,19803,1999,2309,807,196,0,105279],2024:[36372,18597,24494,2042,2259,1740,139,0,88034],2025:[16391,12888,13303,1124,1864,445,417,0,48313]}

# --- Recipients -----------------------------------------------------------------------------------------
# Totals by era and the five largest country recipients, constant FY2025 US$ million. Entries the dataset
# labels "World" or as a region (money not assigned to one country) are left out of the rankings.
eras = [
 {"label":"1946–1952","name":"Reconstruction","total":449817,"top":[["United Kingdom",85349],["France",68742],["Germany",46105],["Italy",38392],["Japan",24055]],
  "reg":{"Europe and Eurasia":354730,"East Asia and Oceania":61285,"World":25429,"South and Central Asia":3140,"Western Hemisphere":2710,"Middle East and North Africa":2365,"Sub-Saharan Africa":159}},
 {"label":"1953–1961","name":"Containment in Asia","total":383964,"top":[["South Korea",38440],["Taiwan",27100],["Turkey",22572],["India",20588],["South Vietnam",19181]],
  "reg":{"Europe and Eurasia":132488,"East Asia and Oceania":115339,"World":45536,"South and Central Asia":39540,"Middle East and North Africa":28855,"Western Hemisphere":18277,"Sub-Saharan Africa":3930}},
 {"label":"1962–1975","name":"Vietnam and development","total":656242,"top":[["South Vietnam",139035],["India",49920],["South Korea",48897],["Israel",29900],["Turkey",27932]],
  "reg":{"East Asia and Oceania":263365,"World":88922,"South and Central Asia":84112,"Western Hemisphere":73500,"Middle East and North Africa":67544,"Europe and Eurasia":54011,"Sub-Saharan Africa":24787}},
 {"label":"1976–1990","name":"Camp David","total":542962,"top":[["Israel",119951],["Egypt",79870],["Turkey",18424],["Pakistan",15069],["Greece",12131]],
  "reg":{"Middle East and North Africa":219540,"World":123843,"Europe and Eurasia":46500,"Western Hemisphere":46099,"Sub-Saharan Africa":37282,"South and Central Asia":35608,"East Asia and Oceania":34089}},
 {"label":"1991–2001","name":"After the Cold War","total":334487,"top":[["Israel",67091],["Egypt",44408],["Russia",12803],["Turkey",7480],["Colombia",4166]],
  "reg":{"Middle East and North Africa":120975,"World":73204,"Europe and Eurasia":54799,"Sub-Saharan Africa":32316,"Western Hemisphere":28585,"East Asia and Oceania":12582,"South and Central Asia":12026}},
 {"label":"2002–2021","name":"Wars and global health","total":1210416,"top":[["Afghanistan",166722],["Iraq",106127],["Israel",84018],["Egypt",44894],["Jordan",30693]],
  "reg":{"Middle East and North Africa":325030,"Sub-Saharan Africa":244973,"World":232585,"South and Central Asia":218844,"Western Hemisphere":78437,"Europe and Eurasia":71219,"East Asia and Oceania":39327}},
 {"label":"2022–2025","name":"Ukraine and retrenchment","total":328271,"top":[["Ukraine",117431],["Israel",17444],["Jordan",6601],["Ethiopia",6166],["Democratic Republic of the Congo",3960]],
  "reg":{"Europe and Eurasia":127371,"Sub-Saharan Africa":63545,"World":54553,"Middle East and North Africa":44465,"Western Hemisphere":14190,"South and Central Asia":12089,"East Asia and Oceania":12058}},
]
cumulative = {"total":3906159,"top":[["Israel",323783],["Egypt",182081],["Afghanistan",174747],["South Vietnam",158229],["Ukraine",129950],["Iraq",108628],["South Korea",103544],["United Kingdom",95939],["India",90618],["Turkey",88103],["France",85830],["Pakistan",84596]],"world":614775}
# Ten largest country recipients in FY2025, with FY2024 for comparison: [name, FY2024, FY2025], constant FY2025 US$ million
recent = [["Ukraine",25471,18007],["Israel",6999,3305],["Jordan",1871,1619],["Ethiopia",1368,852],["Nigeria",953,620],["West Bank and Gaza",963,565],["Kenya",1004,562],["Sudan",825,548],["Mozambique",843,503],["Lebanon",509,500]]
recent_other = [["Uganda",693,455],["Democratic Republic of the Congo",1450,453],["Taiwan",1540,300],["Indonesia",820,112]]
countries_with_obligations = {"2024":185,"2025":174}
income = {"2024":{"Low income":12772,"Lower middle income":36980,"Upper middle income":7281,"High income":8965,"Not assigned to an income group":22036},
          "2025":{"Low income":5557,"Lower middle income":24142,"Upper middle income":4256,"High income":3804,"Not assigned to an income group":10553}}
# Largest funding accounts, FY2024 obligations, constant FY2025 US$ million: [agency the money was appropriated to, account, amount]
accounts24 = [["Defense","Operation and Maintenance, Defense-Wide",13629],["State","Foreign Military Financing",12190],["State","Global Health Programs",11246],["USAID","Economic Support Fund",10036],["USAID","International Disaster Assistance",7898],["State","Migration and Refugee Assistance",4501],["Defense","Presidential Drawdown Authority",4458],["USAID","Development Assistance",4061],["Agriculture","Food for Peace (P.L. 480 Title II)",2982],["USAID","Operating Expenses",1922]]

# --- FY2026 enacted appropriations by title (CRS R48624, Table A-1), US$ million ------------------------
titles = [
 ["Title I","Department of State and related agencies",16619.16,11940.09,16633.23],
 ["Title II","Administration of assistance",1914.60,None,174.49],
 ["Title III","Bilateral economic assistance",22570.98,11394.76,23351.35],
 ["Title IV","International security assistance",8933.01,6145.00,8883.01],
 ["Title V","Multilateral assistance",2135.22,1376.94,1870.14],
 ["Title VI","Export and investment assistance",757.31,287.46,723.31],
 ["Title VII","General provisions and cancellations of earlier funds",-1052.83,-22301.90,-1561.53],
]
titles_total = [51877.45, 8842.35, 50074.00]

# --- Direct investment ----------------------------------------------------------------------------------
# World Bank WDI: BM.KLT.DINV.CD.WD (net outflows) and BX.KLT.DINV.CD.WD (net inflows), US$ billion, current
fdi_out = {1970:6.5,1971:5.6,1972:7.3,1973:9.3,1974:5.2,1975:13.7,1976:11.3,1977:11.3,1978:14.4,1979:24.7,1980:19,1981:10.1,1982:7.8,1983:8.8,1984:12.8,1985:3.7,1986:19.5,1987:39.8,1988:21.7,1989:51,1990:59.9,1991:49.3,1992:58.8,1993:82.8,1994:90,1995:110.1,1996:103,1997:121.4,1998:174.8,1999:247.5,2000:186.4,2001:146,2002:179,2003:195.2,2004:374,2005:52.6,2006:283.8,2007:523.9,2008:343.6,2009:312.6,2010:349.8,2011:436.6,2012:377.2,2013:392.8,2014:387.5,2015:302.1,2016:299.8,2017:409.4,2018:-130.7,2019:114.9,2020:282.3,2021:342.2,2022:401.9,2023:359.2,2024:218.9,2025:389.6}
fdi_in = {1970:1.2,1971:0.8,1972:1.3,1973:1.9,1974:3.5,1975:2.3,1976:2.9,1977:2.9,1978:5.5,1979:8.1,1980:16.7,1981:25.7,1982:21.2,1983:11.5,1984:25.2,1985:9.6,1986:30.9,1987:63.2,1988:56.9,1989:75.8,1990:71.2,1991:34.6,1992:30.3,1993:50.2,1994:55.9,1995:69.1,1996:97.7,1997:122.2,1998:211.2,1999:312.4,2000:349.1,2001:172.5,2002:111.1,2003:117.1,2004:213.6,2005:142.3,2006:298.5,2007:346.6,2008:341.1,2009:161.1,2010:264,2011:263.5,2012:250.3,2013:288.1,2014:251.9,2015:511.4,2016:474.4,2017:380.8,2018:214.7,2019:316,2020:137.1,2021:478,2022:425.8,2023:349.7,2024:248.6,2025:307}
# BEA: US direct investment abroad, position at year-end 2025, historical-cost basis, US$ million
usdia_total = 7135807
usdia_regions = [["Europe",4300157],["Asia and Pacific",1188336],["Latin America and other Western Hemisphere",1022006],["Canada",488080],["Middle East",99324],["Africa",37905]]
usdia_hosts = [["United Kingdom",1114698],["Netherlands",1044001],["Luxembourg",645305],["Ireland",511905],["Canada",488080],["Singapore",484167],["UK Caribbean islands",350999],["Germany",239292],["Switzerland",235198],["Bermuda",196789],["Australia",190410],["Mexico",168849]]
usdia_industry = [["Holding companies (nonbank)",3265295],["Manufacturing",1136713],["Finance and insurance, except banks",961564],["Other industries",474800],["Information",474284],["Wholesale trade",268720],["Professional, scientific and technical services",212779],["Banks",180560],["Mining",161093]]
# Where the two meet: FY2025 aid obligations (constant US$ million) and the US direct investment position at end-2025 (US$ million)
overlap = [["Ukraine",18007,1501],["Israel",3305,59698],["Jordan",1619,202],["Ethiopia",852,37],["Nigeria",620,4555],["Kenya",562,420],["Mozambique",503,1214],["Lebanon",500,537]]
fdius_total = 5860000  # BEA: foreign direct investment position in the United States, end-2025, about $5.86 trillion

# --- Checks ---------------------------------------------------------------------------------------------
for y, row in reg.items():
    assert abs(sum(row) - obl[y][1]) <= 4, ("region sum", y, sum(row), obl[y][1])
for y, row in cat.items():
    assert abs(sum(row) - obl[y][1]) <= 5, ("category sum", y, sum(row), obl[y][1])
for y, row in ag.items():
    assert row[-1] == obl[y][1], ("agency total", y)
    assert sum(row[:-1]) <= row[-1] + 2
for e in eras:
    a, b = [int(x) for x in e["label"].split("–")]
    s = sum(obl[y][1] for y in range(a, b + 1))
    # the 1976 transition quarter (11,306) sits in the dataset's totals for no fiscal year used here
    assert abs(s - e["total"]) <= 30, ("era total", e["label"], s, e["total"])
    assert abs(sum(e["reg"].values()) - e["total"]) <= 30, ("era regions", e["label"])
assert abs(sum(v for _, v in usdia_regions) - usdia_total) <= 2
assert abs(sum(v for _, v in usdia_industry) - usdia_total) <= 2
assert abs(sum(t[4] for t in titles) - titles_total[2]) < 0.02, sum(t[4] for t in titles)
assert abs(sum(t[2] for t in titles) - titles_total[0]) < 0.02, sum(t[2] for t in titles)
total_all = sum(v[1] for v in obl.values())
print("sum 1946-2025 constant:", total_all, "dataset cumulative (incl. transition quarter):", cumulative["total"], "diff", cumulative["total"] - total_all)

out = dict(
    meta=dict(fa_updated="December 2, 2026", wb_updated="November 11, 2026", bea_release="July 21, 2026", constant_base="fiscal year 2025"),
    obl={str(k): v for k, v in obl.items()}, dis={str(k): v for k, v in dis.items()},
    regions=regions, reg={str(k): v for k, v in reg.items()},
    cats=cats, cat={str(k): v for k, v in cat.items()},
    agencies=agencies, ag={str(k): v for k, v in ag.items()},
    eras=eras, cumulative=cumulative, recent=recent, recent_other=recent_other,
    countries_with_obligations=countries_with_obligations, income=income, accounts24=accounts24,
    titles=titles, titles_total=titles_total,
    fdi_out={str(k): v for k, v in fdi_out.items()}, fdi_in={str(k): v for k, v in fdi_in.items()},
    usdia_total=usdia_total, usdia_regions=usdia_regions, usdia_hosts=usdia_hosts, usdia_industry=usdia_industry,
    overlap=overlap, fdius_total=fdius_total,
)
Path(__file__).with_name("data.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("wrote data.json")
