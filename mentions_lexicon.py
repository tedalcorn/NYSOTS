"""Words a constituency would search a State of the State book for.

Each group is a constituency or community with a stake in the Governor's agenda. Each term is
(label, pattern, flags). Patterns are regular expressions matched on whole words unless they say otherwise.
Flags: "cs" = case-sensitive (for words like Black, Pride, ICE that mean something else in lower case).

Add a group or a term here and rerun build_mentions.py. Nothing else needs to change.

Where an everyday word would swamp the count with other meanings, the pattern excludes the known ones
("credit union", "native species", "Asian longhorned beetle"). Those exclusions are listed with the term so
they can be checked. The site shows every hit in context, so a wrong match is visible, not buried in a total.
"""

W = r"(?<![A-Za-z])"   # word start
E = r"(?![A-Za-z])"    # word end


def w(body):
    return W + r"(?:" + body + r")" + E


GROUPS = [
    {
        "id": "labor",
        "name": "Organized labor",
        "terms": [
            ("union", w(r"(?<!credit )(?<!European )(?<!Soviet )(?<!of the )(?<!in the )(?<!Cooper )(?<!Times )(?<!Times-)(?<!times-)unions?") + r"(?! Square)(?! College)(?! Station)(?! Avenue)(?! Street)(?! Turnpike)", ""),
            ("unionize / unionized", w(r"unioniz\w+|non-?union"), ""),
            ("organized labor / labor movement", w(r"organized labor|labor movement|labor leaders?|labor organizations?|labor partners?"), ""),
            ("collective bargaining", w(r"collective(?:ly)? bargain\w*|bargaining"), ""),
            ("prevailing wage", w(r"prevailing wages?"), ""),
            ("project labor agreement", w(r"project labor agreements?|PLAs?|labor peace"), "cs"),
            ("building trades", w(r"building trades|construction trades|trades unions?|skilled trades"), ""),
            ("apprenticeship", w(r"(?:pre-?)?apprentice(?:ship)?s?"), ""),
            ("labor standards", w(r"labor standards|labor protections|labor law|workers[’'] rights|worker protections?|right to organize|wage theft"), ""),
            ("named unions", w(r"AFL-?CIO|SEIU|1199|NYSUT|UFT|CSEA|PEF|DC ?37|32BJ|Teamsters|TWU|CWA|NYSNA|UAW|RWDSU|IBEW|LIUNA|UUP|Hotel Trades|Building and Construction Trades Council"), "cs"),
            ("public employees / civil servants", w(r"public employees?|public servants?|civil servants?|state workers?|state workforce|public sector work\w+"), ""),
        ],
    },
    {
        "id": "workers",
        "name": "Frontline and care workers",
        "terms": [
            ("nurses", w(r"nurses?|nursing workforce"), ""),
            ("home care / direct care workers", w(r"home (?:health )?care (?:workers?|aides?)|home health aides?|direct care (?:workers?|professionals?|staff)|direct support professionals?|caregivers?"), ""),
            ("health care workers", w(r"health ?care workers?|health ?care workforce|frontline workers?|essential workers?"), ""),
            ("teachers / educators", w(r"teachers?|educators?|paraprofessionals?"), ""),
            ("child care workers", w(r"child ?care (?:workers?|workforce|providers?)|early childhood educators?"), ""),
            ("firefighters / EMS", w(r"firefighters?|first responders?|EMTs?|paramedics?|emergency medical (?:services|technicians?)|volunteer fire\w*"), ""),
            ("farmworkers", w(r"farm ?workers?|agricultural workers?"), ""),
            ("gig / delivery / retail workers", w(r"gig workers?|delivery workers?|app-based workers?|retail workers?|warehouse workers?|domestic workers?|freelanc\w+"), ""),
            ("minimum wage / paid leave", w(r"minimum wage|paid (?:family |sick |parental |prenatal |medical )?leave|living wage|tipped"), ""),
        ],
    },
    {
        "id": "black",
        "name": "Black New Yorkers",
        "terms": [
            ("Black", w(r"Black(?! ?Friday)(?! ?Rock)(?! River)(?! Sea)(?! ?out)(?! market)(?! box)(?! bear)"), "cs"),
            ("African American", w(r"African[- ]Americans?"), ""),
            ("Juneteenth / reparations / slavery", w(r"Juneteenth|reparations?|slavery|enslaved|Underground Railroad|Harriet Tubman"), ""),
            ("HBCU / historically Black", w(r"HBCUs?|historically Black"), ""),
            ("Caribbean / West Indian / African", w(r"Caribbean|West Indian|Haitian|Jamaican|African(?![- ]American)"), ""),
            ("Harlem / Central Brooklyn / East Buffalo", w(r"Harlem|Bedford[- ]Stuyvesant|Brownsville|East New York|Crown Heights|East Buffalo|East Side of Buffalo|Southeast Queens"), "cs"),
        ],
    },
    {
        "id": "race",
        "name": "Race, equity and civil rights",
        "terms": [
            ("race / racial", w(r"racial(?:ly)?|races?(?= and| or|,|-based| equity| ethnic)|(?<=by )race|(?<=of )race(?= )"), ""),
            ("racism / racist", w(r"racis[mt]s?|anti-?racis[mt]|white suprem\w+"), ""),
            ("disparity / disparities", w(r"disparit(?:y|ies)|inequit(?:y|ies|able)|inequalit(?:y|ies)|disproportionate(?:ly)?"), ""),
            ("equity / equitable", w(r"(?<![Pp]rivate )(?<![Hh]ome )equit(?:y|able|ably)(?! investment)(?! firm)(?! fund)(?! stake)"), ""),
            ("communities / people of color", w(r"communit(?:y|ies) of color|people of color|persons? of color|New Yorkers of color|students of color|women of color|BIPOC|non-?white"), ""),
            ("minority / minorities", w(r"minorit(?:y|ies)(?!-? ?(?:and|&) ?women)(?! leader)"), ""),
            ("MWBE", w(r"MWBEs?|M/WBEs?|minority[- ]and[- ]women[- ]owned|minority[- ]owned|women[- ]owned|SDVOBs?"), ""),
            ("discrimination", w(r"discriminat\w+|bias(?:ed)?|prejudice|bigotry"), ""),
            ("civil rights / human rights", w(r"civil rights|human rights|equal rights|voting rights|equal protection"), ""),
            ("hate crimes", w(r"hate crimes?|hate and bias|hate[- ]fueled|hate speech|extremis[mt]s?|domestic terror\w*"), ""),
            ("underserved / marginalized", w(r"underserved|under-?represented|marginalized|historically (?:excluded|disadvantaged|underserved|marginalized)|disadvantaged|redlin\w+|segregat\w+"), ""),
            ("diversity / inclusion", w(r"divers(?:e|ity)|inclusi(?:on|ve)|DEI|multicultural"), ""),
        ],
    },
    {
        "id": "latino",
        "name": "Latino New Yorkers",
        "terms": [
            ("Latino / Latina / Latinx", w(r"Latin[oaex]s?|Latin@|Latine"), "cs"),
            ("Hispanic", w(r"Hispanics?"), ""),
            ("Puerto Rico / Puerto Rican", w(r"Puerto Ric\w+|Boricua"), ""),
            ("Dominican / Mexican / other", w(r"Dominicans?|Mexicans?|Colombians?|Ecuadorian?s?|Salvadoran?s?|Venezuelan?s?|Central American|South American|Latin American?"), ""),
            ("Spanish", w(r"Spanish(?:-speaking)?|bilingual"), ""),
        ],
    },
    {
        "id": "aapi",
        "name": "Asian American and Pacific Islander New Yorkers",
        "terms": [
            ("Asian / Asian American", w(r"Asians?(?! long)(?! carp)(?! clam)(?! giant)|Asian[- ]Americans?|anti-Asian"), "cs"),
            ("AAPI / AANHPI", w(r"AAPI|AANHPI|AA and NH/PI|Pacific Islanders?|Native Hawaiians?"), "cs"),
            ("Chinese / Korean / South Asian / other", w(r"Chinese|Koreans?|South Asians?|Indian[- ]Americans?|Bangladeshis?|Pakistanis?|Filipin[oa]s?|Vietnamese|Japanese|Chinatown|Flushing"), "cs"),
            ("Lunar New Year", w(r"Lunar New Year"), ""),
        ],
    },
    {
        "id": "indigenous",
        "name": "Indigenous nations",
        "terms": [
            ("Indigenous", w(r"Indigenous"), ""),
            ("Native American / Native", w(r"Native Americans?|Native (?:nations?|peoples?|communit(?:y|ies)|students?|lands?|New Yorkers)|American Indians?|Indian (?:Nations?|Country|Law|Child Welfare)"), "cs"),
            ("tribe / tribal", w(r"tribes?|tribal"), ""),
            ("nation / nations (as governments)", w(r"(?:Indian|Native|Tribal|Indigenous|Sovereign) Nations?|Nations? (?:of New York|territor\w+)|nation-to-nation|sovereign\w*"), ""),
            ("named nations", w(r"Seneca Nation|Seneca (?:people|territor\w+)|Haudenosaunee|Iroquois|Onondaga Nation|Mohawk (?:Nation|people|Tribe|territor\w+|communit\w+)|Oneida (?:Indian )?Nation|Cayuga Nation|Tuscarora|Tonawanda (?:Band|Seneca)|Shinnecock|Unkechaug|Akwesasne|St\. Regis"), "cs"),
            ("Indigenous Peoples' Day / mascots / repatriation", w(r"Indigenous Peoples[’']? Day|mascots?|repatriat\w+|ancestral"), ""),
        ],
    },
    {
        "id": "heritage",
        "name": "European heritage communities",
        "terms": [
            ("Irish", w(r"Irish|Ireland|St\. Patrick"), "cs"),
            ("Italian", w(r"Italians?|Italian[- ]Americans?|Columbus Day"), "cs"),
            ("Polish / Greek / Eastern European", w(r"Polish|Polonia|Greeks?|Eastern European|Russian(?:-speaking)?"), "cs"),
            ("Ukraine / Ukrainian", w(r"Ukrain\w+"), ""),
        ],
    },
    {
        "id": "jewish",
        "name": "Jewish New Yorkers",
        "terms": [
            ("Jewish / Jews", w(r"Jewish|Jews?"), "cs"),
            ("antisemitism", w(r"anti-?semiti\w+|anti-?Semit\w+"), ""),
            ("Holocaust", w(r"Holocaust"), ""),
            ("Israel", w(r"Israelis?|Israel"), "cs"),
            ("synagogue / yeshiva / Orthodox", w(r"synagogues?|yeshivas?|Orthodox|Hasidi[cm]|kosher|rabbis?|Hanukkah|Passover"), ""),
        ],
    },
    {
        "id": "muslim",
        "name": "Muslim New Yorkers",
        "terms": [
            ("Muslim / Islam", w(r"Muslims?|Islam(?:ic)?"), "cs"),
            ("Islamophobia", w(r"Islamophobi\w+|anti-Muslim"), ""),
            ("mosque / halal / Eid", w(r"mosques?|masjids?|halal|Eid|Ramadan|imams?"), ""),
        ],
    },
    {
        "id": "catholic",
        "name": "Catholic New Yorkers",
        "terms": [
            ("Catholic", w(r"Catholics?"), "cs"),
            ("diocese / parish / parochial", w(r"dioces\w+|archdioces\w+|parish(?:es)?|parochial|Catholic Charities"), ""),
        ],
    },
    {
        "id": "protestant",
        "name": "Protestant and evangelical Christians, the Black church",
        "terms": [
            ("Christian", w(r"Christians?|Christianity"), "cs"),
            ("Protestant / evangelical / denominations", w(r"Protestants?|evangelical\w*|Baptists?|Methodists?|Pentecostal\w*|Episcopal\w*|Lutherans?|Presbyterian\w*|AME"), "cs"),
            ("church / pastor / congregation", w(r"church(?:es)?|pastors?|ministers?(?! of)|reverends?|congregations?"), ""),
        ],
    },
    {
        "id": "hindu",
        "name": "Hindu New Yorkers",
        "terms": [
            ("Hindu", w(r"Hindus?|Hinduism|anti-Hindu|Hinduphobia"), ""),
            ("Diwali / mandir", w(r"Diwali|mandirs?|Hindu temples?"), ""),
        ],
    },
    {
        "id": "sikh",
        "name": "Sikh New Yorkers",
        "terms": [
            ("Sikh", w(r"Sikhs?|Sikhism|anti-Sikh"), ""),
            ("gurdwara / Vaisakhi", w(r"gurdwaras?|Vaisakhi|turbans?"), ""),
        ],
    },
    {
        "id": "buddhist",
        "name": "Buddhist New Yorkers",
        "terms": [
            ("Buddhist", w(r"Buddhists?|Buddhism"), ""),
        ],
    },
    {
        "id": "faith",
        "name": "Faith in general (no tradition named)",
        "terms": [
            ("faith / faith-based", w(r"faith-based|faith (?:leaders?|communit(?:y|ies)|institutions?|organizations?|groups?)|interfaith|people of faith"), ""),
            ("religious / religion", w(r"religio(?:us|n|ns)"), ""),
            ("houses of worship", w(r"houses? of worship|places? of worship"), ""),
            ("clergy", w(r"clergy"), ""),
        ],
    },
    {
        "id": "arab",
        "name": "Arab and Middle Eastern New Yorkers",
        "terms": [
            ("Arab / Arab American", w(r"Arabs?|Arab[- ]Americans?|Arabic|anti-Arab"), "cs"),
            ("Middle Eastern / North African", w(r"Middle Eastern|North African|MENA"), "cs"),
            ("Palestinian / Yemeni / other", w(r"Palestin\w+|Yemeni\w*|Egyptians?|Lebanese|Syrians?"), "cs"),
        ],
    },
    {
        "id": "lgbtq",
        "name": "LGBTQ+ New Yorkers",
        "terms": [
            ("LGBTQ (all spellings)", r"(?<![A-Za-z])(?:LGBTQ?I?A?(?:2S)?\+?|TGNCNB|TGNC|2SLGBTQ\w*\+?)(?![A-Za-z])", "cs"),
            ("gay / lesbian / bisexual / queer", w(r"gay|lesbians?|bisexual|queer|same-sex"), ""),
            ("transgender / trans", w(r"transgender|trans(?= (?:people|New Yorkers|youth|women|men|community|individuals|rights|and))|non-?binary|gender[- ]non-?conforming|gender[- ]expansive|intersex"), ""),
            ("gender identity / sexual orientation", w(r"gender identity|gender expression|sexual orientation|gender[- ]affirming|gender “X”|gender \"X\"|gender X"), ""),
            ("Pride / Stonewall", w(r"Pride (?:Month|flag|parade)|Stonewall|GENDA|marriage equality"), "cs"),
            ("HIV / AIDS", w(r"HIV|AIDS|PrEP"), "cs"),
        ],
    },
    {
        "id": "women",
        "name": "Women and reproductive rights",
        "terms": [
            ("women / woman", w(r"wom[ae]n(?:[’']s)?(?!-? ?owned)"), ""),
            ("abortion", w(r"abortions?|pro-choice|Roe|Dobbs|mifepristone"), ""),
            ("reproductive", w(r"reproductive|contracepti\w+|birth control|family planning|IVF|fertility"), ""),
            ("maternal / pregnancy", w(r"maternal|maternity|pregnan\w+|prenatal|postpartum|perinatal|doulas?|midwi(?:fe|ves|fery)|birthing|moms?|mothers?"), ""),
            ("gender equity / pay equity", w(r"gender (?:equity|equality|gap|pay gap|wage gap|parity|justice)|pay equity|equal pay|pay transparency|Equal Rights Amendment"), ""),
            ("domestic and gender-based violence", w(r"domestic violence|gender-based violence|intimate partner violence|sexual (?:assault|violence|harassment|abuse)|survivors?|rape|human trafficking"), ""),
            ("menopause / breast cancer / women's health", w(r"menopaus\w+|breast cancer|mammogra\w+|cervical|menstrual|endometriosis|women[’']s health"), ""),
            ("girls", w(r"girls?"), ""),
        ],
    },
    {
        "id": "immigrants",
        "name": "Immigrants",
        "terms": [
            ("immigrant / immigration", w(r"immigrants?|immigration"), ""),
            ("migrant / asylum seeker", w(r"migrants?|asylum(?:[- ]seekers?)?|asylees?|new arrivals"), ""),
            ("refugee", w(r"refugees?|resettlement"), ""),
            ("undocumented / deportation", w(r"undocumented|deport\w+|immigration (?:status|enforcement)|regardless of (?:immigration )?status|mixed-status"), ""),
            ("ICE / federal enforcement", w(r"ICE|Immigration and Customs Enforcement|Border Patrol|CBP"), "cs"),
            ("New Americans", w(r"New Americans?|newcomers?|foreign-born"), "cs"),
            ("Dreamers / DACA / citizenship", w(r"DREAMers?|Dreamers?|DACA|DREAM Act|naturaliz\w+|(?<!digital )citizenship|work authorization|TPS"), "cs"),
            ("language access / English learners", w(r"language access|limited English proficien\w+|LEP|English (?:language )?learners?|multilingual learners?|ELLs?|ESOL|ESL|interpret(?:ation|er)s?(?: services)?|translation(?: services)?|translators?"), ""),
        ],
    },
    {
        "id": "seniors",
        "name": "Older New Yorkers",
        "terms": [
            ("seniors / senior citizens", w(r"seniors(?! (?:in|at) (?:high school|college))(?! year)|senior (?:citizens?|housing|centers?|living|New Yorkers)|(?<!high school )(?<!college )seniors?[’'](?!s)"), ""),
            ("older adults / older New Yorkers", w(r"older (?:adults?|New Yorkers|residents|people|individuals|persons|workers|homeowners|population)|elder(?:ly|s)?|elder abuse|age[- ]friendly"), ""),
            ("aging", w(r"aging|ageis[mt]|age in place|Master Plan for Aging|NYSOFA"), ""),
            ("retirees / pensions / Social Security", w(r"retire(?:es?|d|ment)|pensions?|Social Security|fixed incomes?"), ""),
            ("Medicare / long-term care / nursing homes", w(r"Medicare|long-?term care|nursing homes?|assisted living|home care|EPIC"), "cs"),
            ("dementia / Alzheimer's", w(r"Alzheimer[’']?s?|dementia"), ""),
        ],
    },
    {
        "id": "disability",
        "name": "People with disabilities",
        "terms": [
            ("disability / disabilities / disabled", w(r"disabilit(?:y|ies)|disabled"), ""),
            ("developmental disabilities / OPWDD", w(r"developmental(?:ly)? disab\w+|intellectual (?:and|or|and/or) developmental|I/DD|IDD|OPWDD|autis[mt]\w*|neurodiver\w+"), ""),
            ("accessible / accessibility", w(r"accessibility|ADA(?:-compliant|-accessible)?|wheelchairs?|Access-A-Ride|paratransit|universal design"), "cs"),
            ("deaf / blind", w(r"[Dd]eaf(?:blind)?|hard of hearing|blind(?:ness)?|visually impaired|low vision|sign language|ASL"), "cs"),
            ("special education", w(r"special education|students with disabilities|IEPs?|early intervention|853 schools?|4201 schools?"), ""),
            ("independent living / Olmstead", w(r"independent living|Olmstead|most integrated setting|community[- ]based services|self-direct\w+|CDPAP|consumer directed"), ""),
            ("Chief Disability Officer / model employer", w(r"Chief Disability Officer|model employer|employment first|subminimum wage|supported employment"), ""),
        ],
    },
    {
        "id": "veterans",
        "name": "Veterans and military families",
        "terms": [
            ("veteran / veterans", w(r"veterans?[’']?"), ""),
            ("military / service members", w(r"military|service ?members?|servicemen|armed forces|active[- ]duty|troops|soldiers?"), ""),
            ("National Guard", w(r"National Guard|Naval Militia|New York Guard|Fort Drum"), ""),
            ("Gold Star / Dwyer", w(r"Gold Star|Dwyer|Purple Heart|PTSD|post-traumatic"), ""),
        ],
    },
    {
        "id": "tenants",
        "name": "Tenants, public housing and homeless New Yorkers",
        "terms": [
            ("tenant / renter", w(r"tenants?[’']?|renters?[’']?"), ""),
            ("rent / rents", w(r"rents?|rental|rent[- ](?:stabiliz\w+|regulat\w+|control\w*|burdened?|freeze)"), ""),
            ("eviction", w(r"evict\w+|good cause|landlords?|tenant harassment"), ""),
            ("NYCHA / public housing", w(r"NYCHA|public housing|Section 8|vouchers?|Mitchell-Lama"), ""),
            ("affordable housing", w(r"affordable (?:housing|homes?|units?|apartments?)|supportive housing|low-income housing"), ""),
            ("homeless / shelter", w(r"homeless(?:ness)?|unhoused|shelters?|street homeless\w*"), ""),
        ],
    },
    {
        "id": "homeowners",
        "name": "Homeowners and suburbs",
        "terms": [
            ("homeowner / homeownership", w(r"home ?owners?[’']?|home ?ownership|home ?buyers?|first-time (?:home )?buyers?|starter homes?"), ""),
            ("property taxes / STAR", w(r"property tax\w*|STAR|tax cap|SALT|state and local tax"), "cs"),
            ("suburb / suburban", w(r"suburb\w*"), ""),
            ("local control / zoning", w(r"local control|home rule|zoning|local governments?|municipalit(?:y|ies)|towns? and villages?|villages?"), ""),
            ("Long Island", w(r"Long Island(?! Rail)(?! Sound)|Nassau|Suffolk"), "cs"),
            ("Westchester / Hudson Valley", w(r"Westchester|Hudson Valley|Rockland|Orange County|Dutchess|Putnam"), "cs"),
        ],
    },
    {
        "id": "upstate",
        "name": "Upstate regions",
        "terms": [
            ("Upstate", w(r"[Uu]pstate"), "cs"),
            ("Buffalo / Western New York", w(r"Buffalo|Western New York|Erie County|Niagara"), "cs"),
            ("Rochester / Finger Lakes", w(r"Rochester|Finger Lakes|Monroe County"), "cs"),
            ("Syracuse / Central New York", w(r"Syracuse|Central New York|Onondaga County|Micron"), "cs"),
            ("Albany / Capital Region", w(r"Capital Region|Albany(?! Law)|Schenectady|Troy|Saratoga"), "cs"),
            ("North Country / Adirondacks", w(r"North Country|Adirondacks?|Plattsburgh|Watertown|Catskills?"), "cs"),
            ("Southern Tier / Mohawk Valley", w(r"Southern Tier|Binghamton|Mohawk Valley|Utica|Elmira|Ithaca"), "cs"),
        ],
    },
    {
        "id": "nyc",
        "name": "New York City and its boroughs",
        "terms": [
            ("New York City", w(r"New York City|NYC|City of New York|five boroughs"), "cs"),
            ("the Bronx", w(r"Bronx"), "cs"),
            ("Brooklyn", w(r"Brooklyn"), "cs"),
            ("Queens", w(r"Queens"), "cs"),
            ("Manhattan", w(r"Manhattan"), "cs"),
            ("Staten Island", w(r"Staten Island"), "cs"),
            ("downstate", w(r"[Dd]ownstate"), "cs"),
            ("subway / MTA riders", w(r"subways?|MTA|straphangers?|riders?|commuters?"), "cs"),
        ],
    },
    {
        "id": "rural",
        "name": "Farmers and rural New York",
        "terms": [
            ("farm / farmer", w(r"farms?|farmers?[’']?|farming|farmland"), ""),
            ("agriculture", w(r"agricultur\w+|agribusiness|growers?"), ""),
            ("rural", w(r"rural"), ""),
            ("dairy", w(r"dairy|milk"), ""),
            ("hunters / anglers / sportsmen", w(r"hunt(?:ers?|ing)|anglers?|fishing|sportsm[ae]n|snowmobil\w+"), ""),
            ("broadband", w(r"broadband|ConnectALL|high-speed internet"), ""),
        ],
    },
    {
        "id": "working_families",
        "name": "Working families and low-income New Yorkers",
        "terms": [
            ("working families / working people", w(r"working (?:families|people|New Yorkers|parents|class|men and women)|hard-?working"), ""),
            ("middle class", w(r"middle[- ]class|middle[- ]income"), ""),
            ("low-income", w(r"low(?:er)?[- ]income|low[- ]wage|low-and-moderate|low- and moderate-income"), ""),
            ("poverty", w(r"poverty|the poor|working poor|poor (?:families|New Yorkers|communities|children|people|households)|economically disadvantaged|impoverished"), ""),
            ("affordability / cost of living", w(r"affordab(?:le|ility)(?! housing)(?! homes?)(?! units?)(?! apartments?)|cost of living|(?:high|rising|lower(?:ing)?|cut(?:ting)?|reduc(?:e|ing)) (?:the )?costs?|make ends meet|paycheck\w*|inflation"), ""),
            ("SNAP / public assistance / hunger", w(r"SNAP|food stamps|public assistance|cash assistance|safety net|food insecur\w+|hunger|hungry|food banks?|food pantr(?:y|ies)|WIC|EBT"), "cs"),
            ("tax credits for families", w(r"[Cc]hild [Tt]ax [Cc]redit|Earned Income Tax Credit|EITC|Empire State Child Credit|tax cuts?|rebate checks?|inflation refund\w*"), "cs"),
        ],
    },
    {
        "id": "families",
        "name": "Parents, children and youth",
        "terms": [
            ("parents", w(r"parents?[’']?|parenting|moms and dads"), ""),
            ("families", w(r"famil(?:y|ies)"), ""),
            ("children / kids", w(r"child(?:ren)?(?:[’']s)?(?! ?care)|kids?[’']?"), ""),
            ("child care", w(r"child ?care|day ?care|pre-?k(?:indergarten)?|universal pre-?k|3-K|early childhood"), ""),
            ("youth / young people", w(r"youth|young (?:people|adults|New Yorkers|men|women)|teens?|teenagers?|adolescents?"), ""),
            ("foster care", w(r"foster (?:care|youth|children|parents?|families|students)|adopt(?:ion|ive)|kinship"), ""),
            ("babies / infants", w(r"bab(?:y|ies)|infants?|newborns?|toddlers?|diapers?"), ""),
        ],
    },
    {
        "id": "students",
        "name": "Students, SUNY and CUNY",
        "terms": [
            ("students", w(r"students?[’']?"), ""),
            ("SUNY", w(r"SUNY|State University of New York"), "cs"),
            ("CUNY", w(r"CUNY|City University of New York"), "cs"),
            ("community college", w(r"community colleges?"), ""),
            ("tuition / TAP / financial aid", w(r"tuition|TAP|Tuition Assistance Program|financial aid|FAFSA|Excelsior Scholarship|student (?:debt|loans?)|Pell"), "cs"),
            ("public schools / school aid", w(r"public schools?|school districts?|Foundation Aid|school aid|charter schools?"), ""),
            ("school meals / cell phones", w(r"school meals?|school lunch\w*|school breakfast|bell-to-bell|distraction-free|cell ?phones?|smartphones?"), ""),
        ],
    },
    {
        "id": "police",
        "name": "Law enforcement and crime victims",
        "terms": [
            ("police", w(r"police|policing|NYPD|cops?|peace officers?"), ""),
            ("law enforcement", w(r"law enforcement|public safety"), ""),
            ("State Police / troopers", w(r"State Police|troopers?|sheriffs?"), ""),
            ("correction officers", w(r"corrections? officers?|correctional (?:officers?|staff)|DOCCS"), ""),
            ("prosecutors / district attorneys", w(r"prosecut\w+|district attorneys?|DAs?"), "cs"),
            ("crime victims", w(r"victims?[’']?"), ""),
            ("retail theft / subway crime / fentanyl", w(r"retail theft|shoplift\w+|subway (?:crime|safety)|fentanyl|recidivis\w+|repeat offenders?"), ""),
            ("bail / discovery", w(r"bail|discovery|Raise the Age|pretrial"), ""),
        ],
    },
    {
        "id": "justice_reform",
        "name": "Criminal justice reform",
        "terms": [
            ("incarcerated / formerly incarcerated", w(r"(?:formerly )?incarcerat\w+|justice-involved|justice-impacted|returning citizens?"), ""),
            ("reentry", w(r"re-?entry|second chances?|Clean Slate|expunge\w*|seal(?:ing|ed)? (?:of )?(?:criminal )?records?"), ""),
            ("parole / probation", w(r"parole\w*|probation|supervised release|clemency|commutations?"), ""),
            ("prison / jail", w(r"prisons?|jails?|Rikers|correctional facilit(?:y|ies)|solitary|HALT"), ""),
            ("alternatives / violence interruption", w(r"alternatives? to incarceration|diversion|violence interrupt\w+|community violence|credible messengers?|SNUG|restorative justice"), ""),
            ("police accountability", w(r"police (?:accountability|reform|misconduct)|use of force|body[- ]worn cameras?|wrongful(?:ly)? convict\w+|public defen\w+|indigent defense"), ""),
        ],
    },
    {
        "id": "guns",
        "name": "Gun safety",
        "terms": [
            ("gun / guns", w(r"guns?"), ""),
            ("gun violence", w(r"gun violence|shootings?|mass shootings?"), ""),
            ("firearm", w(r"firearms?|ghost guns?|assault weapons?|machine guns?|ammunition|Glock switch\w*|3D[- ]printed"), ""),
            ("red flag / background checks", w(r"red flag|extreme risk protection|ERPOs?|background checks?|concealed carry|safe storage|permit\w*(?= to (?:carry|purchase))"), ""),
        ],
    },
    {
        "id": "climate",
        "name": "Climate and environmental justice advocates",
        "terms": [
            ("climate", w(r"climate"), ""),
            ("environmental justice", w(r"environmental justice|disadvantaged communit(?:y|ies)|frontline communit(?:y|ies)|overburdened|cumulative impacts?"), ""),
            ("clean energy / renewables", w(r"clean energy|renewables?|solar|offshore wind|wind (?:power|energy)|geothermal|heat pumps?|green jobs?"), ""),
            ("fossil fuels / emissions", w(r"fossil fuels?|emissions?|greenhouse gas(?:es)?|decarboniz\w+|natural gas|gas stoves?|cap-and-invest|Climate Act|CLCPA"), ""),
            ("nuclear", w(r"nuclear"), ""),
            ("clean water / air / parks", w(r"clean water|drinking water|lead (?:pipes?|service lines?)|PFAS|forever chemicals|air quality|open space|Environmental Bond Act|Environmental Protection Fund"), ""),
            ("utility bills / ratepayers", w(r"utility (?:bills?|costs?|rates?)|ratepayers?|energy (?:bills?|costs?|affordability)"), ""),
        ],
    },
    {
        "id": "business",
        "name": "Business and employers",
        "terms": [
            ("small business", w(r"small business(?:es)?|mom-and-pop|Main Streets?|entrepreneurs?(?:hip)?"), ""),
            ("business / businesses", w(r"business(?:es)?|employers?|compan(?:y|ies)|industr(?:y|ies)|private sector"), ""),
            ("manufacturing / semiconductors", w(r"manufactur\w+|semiconductors?|chips?|Micron|GlobalFoundries"), ""),
            ("tech / startups / innovation", w(r"tech(?:nology)? (?:sector|industry|companies|jobs)|start-?ups?|quantum|innovation"), ""),
            ("developers / real estate", w(r"developers?|real estate|builders?|421-a|485-x|tax incentives?|tax abatements?"), ""),
            ("regulation / red tape", w(r"red tape|regulatory (?:burden|relief|reform)|streamlin\w+|permitting|cut(?:ting)? costs for business\w*"), ""),
            ("unemployment insurance", w(r"unemployment insurance|UI (?:trust fund|debt)|workers[’'] comp\w*"), ""),
        ],
    },
    {
        "id": "ai",
        "name": "Artificial intelligence",
        "terms": [
            ("AI / artificial intelligence", w(r"artificial intelligence|AI|A\.I\.|generative AI|GenAI"), "cs"),
            ("Empire AI", w(r"Empire AI"), "cs"),
            ("algorithm / automated decisions", w(r"algorithm\w*|automated (?:decision|employment)\w*(?: tools?| systems?)?|machine learning|large language models?|LLMs?"), ""),
            ("chatbots / AI companions", w(r"chatbots?|AI companions?|companion (?:technology|bots?|apps?|models?)"), ""),
            ("deepfakes / AI-generated content", w(r"deepfakes?|AI-generated|synthetic (?:media|content)|digital replicas?"), ""),
            ("data centers", w(r"data centers?"), ""),
        ],
    },
    {
        "id": "health_patients",
        "name": "Patients, mental health and addiction advocates",
        "terms": [
            ("mental health", w(r"mental health|mental illness|behavioral health|psychiatric"), ""),
            ("addiction / overdose", w(r"addiction|overdoses?|opioids?|substance use|naloxone|harm reduction|in recovery|recovery (?:services|supports?|centers?|housing|programs?|communit(?:y|ies))|addiction recovery"), ""),
            ("Medicaid / uninsured", w(r"Medicaid|uninsured|Essential Plan|Child Health Plus|health insurance|medical debt"), ""),
            ("hospitals / safety net", w(r"hospitals?|safety[- ]net (?:hospitals?|providers?)|community health centers?|FQHCs?"), ""),
            ("suicide / 988", w(r"suicid\w+|988|crisis (?:intervention|stabilization|services|teams?)"), ""),
            ("involuntary commitment / Kendra's Law", w(r"involuntary|Kendra[’']s Law|assisted outpatient|AOT"), ""),
            ("prescription drugs / insulin", w(r"prescription drugs?|drug prices?|insulin|pharmac\w+|PBMs?"), ""),
        ],
    },
]
