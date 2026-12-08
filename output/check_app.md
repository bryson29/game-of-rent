# check_app.py results

## 1. The welcome screen and the layout
- **PASS** the welcome screen runs with no exception
- **PASS** title 'The Game of Rent', subtitle 'Where should a finance graduate live?', and two buttons: Begin and the skip button
- **PASS** two sentences on what the visitor will do: Answer a few short questions about where you want to live and what matters most to you. The site then ranks every county in the United States for you, shows the best ones on a map, and lets you compare any two counties.
- **PASS** page title 'The Game of Rent', wide layout, sidebar collapsed and hidden, no page navigation and no sidebar content
- **PASS** the music does not start by itself: no audio element on the welcome screen and music_on is False
- **PASS** the mute button is always on screen: its script runs on every screen and remembers the choice for the session (sessionStorage)

## 2. The questions, answered in a fixed way
- **PASS** the mute button is drawn in the app's own page, never through window.parent (on Streamlit Cloud the app runs inside an iframe and the outer page has no styles or audio), and is fixed in the top right corner
- **PASS** a click that arrives after its question was answered (a double click on a slow connection) is ignored: no exception, no change of stage, and one answer is recorded once (handoff 09, from the cloud log)
- **PASS** Begin opens question 1 (home) with a progress line 'Question 1 of at most 14', a Back button and answer cards
- **PASS** clicking Begin turns the music on (an audio element that loops and autoplays appears)
- **PASS** Back on the first question returns to the welcome
- **PASS** question 2 (distance) appears only because a home county was picked: three cards, and no 'Favors' line
- **PASS** Back returns to question 1 with the earlier answer undone
- **PASS** question 3 (place size) has five cards: big, mid-size, small, countryside, no preference, and no line under them
- **PASS** question 4 ('How much does that matter?') appears because a kind of place was picked: 'A lot' and 'A little'
- **PASS** a trade-off question: two scenario cards, each with its factor's emblem and short label under it (no 'Favors' line), and a progress line
- **PASS** the six data factors were ranked with 10 trade-off questions (at most 10), then the results appeared: 10 questions
- **PASS** the answers gave exactly the weights: 6 for finance salary down to 1 for disaster risk, 3 for distance ('It would be nice'), 6 for place size ('A lot'): {'rent_burden': 4, 'finance_jobs': 5, 'finance_pay': 6, 'unemployment': 3, 'disaster_risk': 1, 'growth': 2, 'home_distance': 3, 'place_size': 6}
- **PASS** home county and place size came from the answers, and the weights equal the quiz weights ('from your answers')
- **PASS** every trade-off pair shown is one of the 15 pairs of the six data factors written in assets/questions.json and involves no distance or place-size factor
- **PASS** in this quiz no scenario text was shown twice, and every text shown is one of that factor's versions in assets/questions.json: 20 cards shown

## 3. The results screen
- **PASS** the results screen runs with no exception
- **PASS** the weights table equals the weights stored and their percents
- **PASS** the weights table equals the weights USED by fit_score.rank_counties (its summary weights and percents for the same answers)
- **PASS** the summary of the answers names the home county, distance, place size, the top factor and 'Set by your answers'
- **PASS** your coat of arms: the emblem of the top factor, large; 'YOUR COAT OF ARMS' as a small label OUTSIDE and above the plaque; the plaque holds only the name and, under it, its motto in quotes
- **PASS** 'Your coat of arms and weights' with a panel of eight dropdowns (0 to 10), closed after the questions, each factor defined once with what higher means
- **PASS** three tabs: Your ranking, Compare two counties, How this works (no 'The map' tab)
- **PASS** a small Start over button is on the results screen
- **PASS** only the open tab is drawn: three charts on the ranking tab (the map, why, pay against rent) and none of the compare tab's
- **PASS** the ranking table's first 10 rows, their counties, states and fit scores equal rank_counties for the same answers: #1 Dallas County, IA
- **PASS** the table is condensed: no index column, one row per county, a column for each of the 8 factors in use; each header has the factor's emblem, label and unit
- **PASS** values in the table are formatted with their units by factors.py, and blanks would read 'no data', never 0

## 4. The order of the ranking tab; the table and the map show the same top N
- **PASS** the order is: top three, map, ranking table, 'Why each county made your top 10' chart, 'Pay against rent' chart: Your top three > plotly:Where your top 10 counties are > The ranking > why-heading > Pay against rent > plotly:Pay against rent
- **PASS** the top three are large and first: three cards, rank 1 marked bigger, each with 'County, ST', its fit score and its two strongest factors with values
- **PASS** the top three are gold, silver and bronze: cards gor-top1, gor-top2, gor-top3 with a numbered rank badge, and the CSS gives them a gold, a silver and a bronze border and tint
- **PASS** the filters are in their own box titled 'Filters' with the note 'Filters hide counties; they do not change scores.', holding Show top, Show only these states and Within N miles (before the top three)
- **PASS** the map: no zoom by scroll wheel or dragging (scrollZoom off, dragmode off) and three always-visible buttons for zoom in, zoom out and reset (Plotly's zoomInGeo, zoomOutGeo, resetGeo)
- **PASS** Show top 10: the table and the map show the same 10 counties: map trace 'Top 10 counties (strong outline)'; chart title 'Where your top 10 counties are'
- **PASS** Show top 25: the table and the map show the same 25 counties: map trace 'Top 25 counties (strong outline)'; chart title 'Where your top 25 counties are'
- **PASS** Show top 50: the table and the map show the same 50 counties: map trace 'Top 50 counties (strong outline)'; chart title 'Where your top 50 counties are'
- **PASS** there is one 'Show top' control (in the Filters panel), and the table, the map and the 'why' chart all follow it
- **PASS** the map: home county in its own color labeled Home, a marker on the #1 county, gray counties named 'not ranked (no data for a factor you chose)'
- **PASS** map: title, legend and colorbar title with units, and the caption says what gray means
- **PASS** map: every ranked county is colored by fit score (top or ranked) and every other county is gray: 1,320 ranked, 1,902 gray
- **PASS** map hover (shown here for the home county, drawn on top): county, state, rank and fit score, and each factor in use with its unit, sent once in the template and as values per county
- **PASS** the other counties' hover has the same template without the home line, and one row per county

## 5. Editing one dropdown changes the ranking
- **PASS** setting finance salary to 0 stores weight 0 and removes the Finance salary column
- **PASS** the ranking is recomputed at once: the table equals rank_counties for the new weights: the #1 county was Dallas County; now Lincoln County
- **PASS** the summary now says the weights were set by you instead of by your answers, and the coat of arms follows the edit: ['- **Weights:** Set by you (you changed them)']
- **PASS** the weights table still equals the weights used (finance salary 0, the others' percents re-based)
- **PASS** the map follows the edit: the star is on the new #1 county
- **PASS** choosing 'No preference' for place size takes that factor out of the ranking (column gone, status Off)
- **PASS** choosing 'Home doesn't matter to me' takes distance out of the ranking

## 6. Start over and the skip button
- **PASS** Start over returns to the welcome with the answers cleared
- **PASS** and the questions can be taken again
- **PASS** 'Skip the questions and set the weights myself' goes straight to the results with every data factor at 5, nothing else in use, the panel open and the music on

## 7. The six data factors at equal weight: Benton County is 70.3752 (70.4), rank 87
- **PASS** rank_counties: Benton 70.3752, rank 87: 70.3752, rank 87
- **PASS** the compare tab shows Benton County rank 87, fit score 70.4
- **PASS** only the six data factors are columns (no distance, no place size) and the weights table shows both as Off

### 'Pay against rent' (chart 2)
- **PASS** pay against rent: one dot per ranked county (1,320), x = rent burden, y = finance salary, with units in the axis titles
- **PASS** the shown top counties are crimson with their names, all other counties small and gray, and there is no home trace when there is no home county
- **PASS** 'Pay against rent' is split at the median rent burden and the median finance salary of the ranked counties: four tinted areas with four different colors and four labels
- **PASS** two dashed lines mark the medians (rent burden and finance salary of the ranked counties), and the top counties and the home county stay highlighted
- **PASS** the median lines are computed from the ranked counties with both values (rent burden median checked independently): 26.24% and $83,176
- **PASS** its caption says where the lines are (the two medians) and why, gives n, the axes cut, how many counties fall outside and the largest one, and the sources and dates: Each dot is one ranked county (n = 1,310 dots drawn of 1,320 ranked). The 10 crimson markers are your top counties, numbered by rank (the key under the chart gi
- **PASS** the axis ranges are the ones the chart facts report (starts at, ends at): x [9.5, 51.55]; y [31944.0, 254995.0]
- **PASS** if rent burden is not in use the chart is still drawn from the data and the caption says so
- **PASS** a home county gets its own color (a green diamond) and its own legend entry

## 8. Filters hide counties; scores and ranks stay national
- **PASS** 'Show only AR': every row is in Arkansas and the rows are the first 10 Arkansas counties of the national ranking
- **PASS** the ranks in the filtered table are the national ranks (not renumbered from 1) and the fit scores are unchanged: best Arkansas rank 47
- **PASS** the page says 'Ranks are among all 1,320 ranked counties; the filter only hides counties'
- **PASS** the map follows the filter: its top counties are the table's, and only Arkansas counties are drawn (others hidden, not gray): 17 ranked and 58 gray Arkansas counties drawn
- **PASS** 'within 100 miles of home' (with Arkansas): only those counties, with national ranks and unchanged fit scores: 5 counties
- **PASS** without a home county there is no miles slider

## 9. Compare tab, zero weights, place size
- **PASS** the compare tab shows Benton County's finance salary as $96,387
- **PASS** the compare tab defaults to Benton County, AR and Pulaski County, AR
- **PASS** only the compare tab is drawn: its two charts (who wins, rent over time) and no ranking-tab chart
- **PASS** the compare tab heading has the crossed swords
- **PASS** each plain sentence reads 'For <factor>, A (value) is N percent lower than B. <winner> comes out ahead on this factor (<direction>).': For rent burden, Benton County is 22.3% against 24.9% in Pulaski County, 2.6 percentage points lower. Benton County comes out ahead on this factor (lower is better).
- **PASS** every weight 0: the ranking tab says so and draws nothing
- **PASS** every weight 0: the compare tab says there is no fit score
- **PASS** choosing Big city: the ranking tab lists place size with 'same band' for the top counties
- **PASS** a county with no rent says so instead of drawing a line; a blank shows 'no data'

## 9b. Compare two counties: every path shows a plain sentence, never a traceback
- **PASS** compare tab, a county that is not ranked, no home county, place size off: no exception, and the page says 'Not ranked under your weights: no value for'
- **PASS** compare tab, a county that is not ranked, place size on (the case that raised KeyError: None): no exception, and the page says 'Place size'
- **PASS** compare tab, an unranked county with a home county set and distance on: no exception, and the page says 'Not ranked under your weights'
- **PASS** compare tab, an unranked county with a home county, distance on and place size on: no exception, and the page says 'Place size'
- **PASS** compare tab, the unranked county is the home county: no exception, and the page says 'Not ranked under your weights'
- **PASS** compare tab, a home county set and place size off (both ranked): no exception, and the page says 'Rank '
- **PASS** compare tab, place size on with no home county (both ranked): no exception, and the page says 'Rank '
- **PASS** compare tab, every weight 0: no exception, and the page says 'there is no fit score'
- **PASS** compare tab, the same county picked twice: no exception, and the page says 'You picked the same county twice'
- **PASS** compare tab, the same unranked county picked twice, place size on: no exception, and the page says 'Not ranked under your weights'
- **PASS** the unranked county's reason names every missing factor in use, including Place size, in plain words
- **PASS** unranked_reason never raises for any county and any set of factors in use (all 3,222 counties, all 8 factors)

## 10. Labels, units, sizes, colors and contrast
- **PASS** chart titles and axis labels (the 'why' chart's title is the heading above its legend)
- **PASS** every chart is at least 600 pixels tall and the map (with its large legend and color bar) is at least 650: {'Pay against rent': 820, 'Where your top 10': 800, 'Why each county': 640, 'Who wins': 600, 'Rent over time': 600}
- **PASS** the 'why' chart is taller, with at least 40 pixels per bar, and grows with the number of counties shown: top 10: 640 px; top 50: 2240 px
- **PASS** the 'why' chart: county names fully visible (automatic left margin), legend left to the page, drawn above the plot in one row with the emblems
- **PASS** the saved picture of the 'why' chart keeps a Plotly legend in one row above the plot (y above 1, horizontal)
- **PASS** full width: every chart and the map are drawn with width 'stretch'
- **PASS** the theme colors are in .streamlit/config.toml and match theme.py: light stone #E3E8EF, ink #17202F, crimson #8B1E1E, card stone #D2D9E4
- **PASS** chart colors: eight distinct colors, each at least 3:1 against the plot background: lowest 3.41:1 (unemployment)
- **PASS** text contrast: body text, captions, table text, chart labels, cards, medals, the banner, the coat-of-arms plaque and the buttons are each at least 4.5:1; large headings at least 3:1: body text on the solid page and on white boxes 14.0/16.4:1; captions on the solid page and on white boxes 8.3/9.7:1; table text (lighter rows, darker rows) 15.7/13.2:1; table header text and its small unit line 11.5/6.8:1; chart labels, ticks and titles (transparent charts on the solid page) 14.0/14.0:1; the four area labels of 'Pay against rent' on their tints 6.4/6.0/7.6/7.1:1; the rank numbers on the top-county markers (white on the top color) and in the key 5.0:1; text on the answer cards and buttons 11.5/8.2:1; text on the gold, silver and bronze cards 8.6/9.9/6.8:1; banner text and caption text (light on dark navy) 12.3/15.4:1; the coat-of-arms name (gold) and motto (light) on the dark plaque 12.3/15.4:1; section headings (large) on the solid page and on white boxes 11.3/13.1:1; the page title in gold on the banner 9.7:1
- **PASS** chart 1 uses the palette color of each factor in use

## 10b. Visual polish: readable text, boxes, map, charts
- **PASS** body text is a little heavier: the body font (EB Garamond, which has a 500 weight, already loaded) is set to weight 500 for text, captions and table units, not bold
- **PASS** no text sits on a brick line: the page is a solid light sheet inside the brick frame (the bricks show only in the frame)
- **PASS** the title banner on the results screen has the welcome banner's size (3.4 rem, bold) and sits closer to the top of the panel (panel top padding 1.1 rem, sheet 0.6 rem)
- **PASS** the Filters panel is fully white (opaque) and bordered boxes elsewhere (the compare tab's fit-score boxes too) have a solid light background
- **PASS** clear space between the top three and the map's title (a 2.2 rem gap right after the cards), and between the ranking table and the note under it (1.1 rem)
- **PASS** the map's title is a heading above the map's frame (so the frame's border never cuts it), and the figure itself carries no title
- **PASS** the map's frame is a visible bordered box and its zoom buttons sit in its top right corner (CSS: right 10 px, top 10 px)
- **PASS** the fit-score color scale is blues: light blue for low to deep navy for high, with the lightest and darkest ends readable on the page: #CFE3F7 to #0A2350; light end 1.1:1 and dark end 13.2:1 against the page
- **PASS** the top counties keep a bold outline and get their own fill (bright crimson, not a blue), the home county a third color (green), and the #1 star stays (gold)
- **PASS** a bigger legend: a color bar 26 px thick and 60 percent wide with 16-18 px text, and legend entries ('not ranked', 'top counties', 'home', '#1') in 18 px text with large markers
- **PASS** the map's legend on the page is HTML inside the map's frame (so it wraps on a phone and never covers the color bar): one entry each for not ranked, top counties, home and #1, in 1.2 rem bold text; the Plotly legend is off on the page
- **PASS** the saved picture of the map keeps its Plotly legend (18 px text) under the map
- **PASS** the 'why' chart and 'Pay against rent' have a transparent background (paper and plot area), so no white box or border; gridlines are dark enough to read
- **PASS** the 'why' chart has no large gap between its legend and the bars: the figure's top margin is 6 px (the legend is the HTML row just above it)
- **PASS** 'Pay against rent': the rank number sits on each top-county marker (instead of the name), the full name is on hover, and a key under the chart lists 'rank, county' in rank order: 10 entries; first '1 Lincoln County, SD'
- **PASS** 'Pay against rent': two top-county markers that sit almost on top of each other get their rank numbers moved above, below or beside the marker, so no two numbers touch (tested with three markers within 8 pixels)
- **PASS** 'Pay against rent': a bigger legend (17 px, constant marker size) and darker, heavier axis titles and tick labels (ink color, weight 700 titles at 16 px, 600 ticks at 14 px)
- **PASS** the top-county color is the same crimson on the map and in 'Pay against rent', and the home county is the same green on both

## 11. The question texts and the question method
- **PASS** assets/questions.json holds a scenario for each of the 15 pairs of the six data factors, at least five versions of each factor's card, and a motto for each of the 8 factors
- **PASS** the finance salary versions read like the example, and every version names the good side of its factor in brackets
- **PASS** no card text has a 'Favors' line any more
- **PASS** the distance question has weights 6, 3 and not used; the place-size question has 'A lot' (6) and 'A little' (3)
- **PASS** merge insertion ranks six factors in at most 10 questions (the fewest possible), 9.6 on average over all 720 orders: most 10, average 9.60, fewest 8
- **PASS** above the either/or questions one plain line says how they work: 'Each question puts two of your priorities side by side. Your choices sort them from most to least important, so we only ask the pairs we need.'
- **PASS** answer cards use plain words: no 'counting house' (or counting-house) anywhere in the cards, prompts or help, and 'banks', 'insurers' and 'finance firms' are used instead
- **PASS** the question prompts keep the medieval style ('Two offers arrive by raven. Which would you take?' is unchanged) while the cards are plainer
- **PASS** 'Finance pay' is now 'Finance salary' everywhere a visitor reads it (label, cards, table headers, charts, How this works), with the description 'Average yearly pay per job in private finance and insurance, 2025.' and the key finance_pay unchanged
- **PASS** the order of the questions and the side of each card are random (40 seeds: several different first questions, both sides used): 14 different first questions; the first factor on the left in 25 of 40
- **PASS** the same seed gives the same questions (a run can be repeated)
- **PASS** in 1,200 random quizzes the final order is exactly the order the answers imply, no quiz needed more than 10 trade-off questions, and no scenario text was ever shown twice in one quiz: average 9.59 trade-off questions, most 10, fewest 8
- **PASS** with five versions a text never has to repeat (a factor is on screen at most 5 times in a quiz); with only three, every quiz would repeat one: most appearances of one factor 5; share of quizzes that would repeat with 3 versions: 100%
- **PASS** whole quiz, 2,000 random visitors: between 8 and 14 questions, with the weights always 6 to 1 for the six, 6, 3 or 0 for distance and place size: average 12.94 questions; fewest 10, most 14
- **PASS** the progress line is the real count of what can remain: it never says more than 14, and 'Question n of at most N' has N equal to the questions asked plus the most still to come

## 12. How this works
- **PASS** assets/how_this_works.md is up to date (regenerating it from factors.py, fit_score.py, quiz.py and the data gives the same text)
- **PASS** only the How this works tab is drawn (no chart)
- **PASS** the tab shows the factor table from factors.py: every label, source and date (eight factors)
- **PASS** rules 1 to 6 appear word for word (from fit_score.py's rule text)
- **PASS** the Benton worked example shows 70.38 and rank 87
- **PASS** section 'The data' is on the page
- **PASS** section 'The factors' is on the page
- **PASS** section 'The questions, and how your answers become weights' is on the page
- **PASS** section 'Changing your answers afterward' is on the page
- **PASS** section 'How the fit score is computed' is on the page
- **PASS** section 'Place size' is on the page
- **PASS** section 'The results page: the filters, the map, the table and the charts' is on the page
- **PASS** section 'Compare two counties' is on the page
- **PASS** section 'Caveats' is on the page
- **PASS** section 'Credits and links' is on the page
- **PASS** How this works says the same as the line above the questions
- **PASS** the questions, merge insertion, the 6-to-1 weights example and the 6, 3 or not used answers are explained
- **PASS** place size: the four bands with their county counts, the source, and Benton's band and metro population
- **PASS** the results page is described: top three, the map (moved to the ranking tab), the table, both charts, 'Pay against rent', the Show top choice and the filters
- **PASS** caveats name DC and finance salary, Connecticut and Alaska code changes, CBP vs QCEW, the different years, relative scores and place size
- **PASS** credits: data sources with links and dates, the three fonts with their license, the music (public domain), and the artwork drawn for this site
- **PASS** no promise of a feature that does not exist ('will be added', 'coming soon', 'Later')
- **PASS** the word 'percentile' is not used for the score anywhere on the page

## 13. The medieval look, the emblems and the music
- **PASS** fonts: Cinzel Decorative (title), Cinzel (headings), EB Garamond (body) are loaded and used, with a serif fallback
- **PASS** the background is a castle at night made in CSS: a dark blue sky gradient, several cloud gradients, a brick pattern drawn as SVG (no downloaded image), light stone panel with a dark stone frame
- **PASS** cards have a thin stone frame and the banner is a dark strip with a castle and a gold edge
- **PASS** the coat-of-arms name is gold in a cleaner font (Cinzel semibold, not the decorative one) and clearly larger than a section heading (1.9 rem against 1.65 rem)
- **PASS** answer cards wrap their text and grow in height, and the cards of a row have the same height (CSS rules)
- **PASS** an SVG emblem for each of the 8 factors, plus crossed swords and a castle, all valid SVG files under 10 KB: 10 files
- **PASS** every emblem shield is filled with its factor's chart color, so an emblem, a legend swatch and a chart bar always agree
- **PASS** the music is assets/greensleeves.ogg: an Ogg Opus file of at most about 1 MB, about a minute long, rendered with sampled instruments by scripts/make_greensleeves_sampled.py: 382 KB, 57.6 seconds
- **PASS** the earlier synthesized music was deleted from assets/ (nothing uses it) and the SoundFont is not in the repository; the music the site plays is the sampled assets/greensleeves.ogg
- **PASS** nothing from Game of Thrones or any other franchise appears in the code, texts or artwork (names, house words, sigils): 31 files scanned

## 14. Code guards
- **PASS** no path from a laptop in any app file
- **PASS** every package the app imports is in requirements.txt, pinned (nothing was added for handoff 05; pyshp / kaleido are not imported by the app): imports ['numpy', 'pandas', 'plotly', 'streamlit']; requirements ['numpy', 'openpyxl', 'pandas', 'plotly', 'streamlit']
- **PASS** the app reads only these files, all under data_clean/ or assets/ (the emblems are assets/emblems/<name>.svg): file names in the code: ['.svg', 'capstone_counties.csv', 'counties_2025.geojson', 'greensleeves.ogg', 'how_this_works.md', 'questions.json', 'rent_history.csv']
- **PASS** assets/counties_2025.geojson is under 10 MB, not in .gitignore, GEOID kept as text, all 3,222 spine counties present: 1.36 MB
- **PASS** the map's shapes are made once (cached), carry only the id and the geometry, and Plotly shares them instead of copying them
- **PASS** the app never downloads anything (no network module imported)
- **PASS** the app does not import data_lab, data_raw or docs
- **PASS** 'County, ST' labels are unique (3,222)

## 15. The eleven audit findings (handoff 09)
- **PASS** finding 1: for 20 random ranked counties under each of three weight setups, the weighted average of the county's bars equals the fit score shown (within 0.05): 60 county bars-sets; largest gap 0.0500
- **PASS** finding 1: on the page, Benton's bars average its fit score (70.4), solid bars, and the caption says both counties are scored among the 1,320 ranked counties: average 70.3752
- **PASS** finding 1: a county that is not ranked gets lighter, hatched bars scored among all counties with a value, and the caption says so: Barbour County
- **PASS** finding 1: with every weight 0 the six data factors are drawn hatched (scored among all counties) and the page does not fail
- **PASS** finding 2, on: with both weights above 0 the sentences, the table and the chart include distance to home (miles) and place size (bands away, with each county's band in words): For place size, Benton County is a mid-size city (same band) and Pulaski County is a mid-size city (same band). Neither comes out ahead on this factor.
- **PASS** finding 2, off: with both weights at 0 (even with a home county and a place size chosen) neither appears in the sentences, the table or the chart
- **PASS** finding 3: the factor table has 'Where it comes from': six factors from the county table from class, two from a new source joined by county code
- **PASS** finding 3: a section describes the Compare two counties tab: sentences, table with US median, the score chart, and rent over time with its source and dates
- **PASS** finding 3: the rent history really runs from January 2015 to September 2026
- **PASS** finding 4: section 7 describes the charts as they are now (blues, crimson top counties with a bold outline, green home, gold star, four tinted labeled areas, numbered markers with a key)
- **PASS** finding 6: the Caveats sentence names Seaford, DE and has no stray digit
- **PASS** finding 6: no other number with a stray digit or broken spacing in How this works, the README, the question texts or the page texts: []
- **PASS** finding 10: section 5 no longer says 'all stated on the methodology page', and the old third bullet is two bullets
- **PASS** finding 5: after Skip the summary says 'Starting weights: all equal (change them below)', there is no top factor, and the plaque is the neutral 'Balanced' one with the crossed swords
- **PASS** finding 5: after Skip, changing one weight gives that factor's coat of arms and 'Set by you'
- **PASS** finding 5: a tie at the top (not all equal) shows '(tied with ...)' on the summary line and above the plaque
- **PASS** finding 5: the tie rule takes the factor the quiz ranked first (distance and place size, which the quiz does not rank, come after)
- **PASS** finding 5: the rule is stated on How this works
- **PASS** finding 7: states read 'Arkansas (AR)', sorted by name (52), on the question and on the results screen
- **PASS** finding 7: 'This is my home county' is disabled until a county is picked, and the CSS makes a disabled card look disabled (gray, dashed, not-allowed cursor)
- **PASS** finding 8, Show top 25: only the first ten markers carry numbers; the other 15 are smaller crimson dots with their names on hover; the key lists the ten
- **PASS** finding 8, Show top 50: only the first ten markers carry numbers; the other 40 are smaller crimson dots with their names on hover; the key lists the ten
- **PASS** finding 9: 'Finance firms' everywhere a visitor reads, no 'Finance jobs' left, the unit line and the code key finance_jobs unchanged
- **PASS** finding 10: percentages are compared in percentage points: For job market, A is 2.4% against 3.2% in B, 0.8 percentage points lower. A comes out ahead on this factor (lower is better).
- **PASS** finding 10: the weights table shows every share with one decimal (20.0%, 16.7%)
- **PASS** finding 10: 'Who wins on each factor', 'Rent over time' and 'Pay against rent' each have one styled section heading and no Plotly title
- **PASS** the cached question texts are read again when assets/questions.json changes (an update of a running app cannot leave old texts in memory)
- **PASS** finding 11: the README says six priorities, ranks every county that has a value for each factor in use (1,320 with all six), and says Finance firms; CLAUDE.md's title says The Game of Rent

## 16. The final audit fixes (handoff 10)
- **PASS** fix 1: Show top 50 and Arkansas, then Start over and Skip: the #1 card is the national #1, no filter is on, and the boxes match: #1 Lincoln County, SD
- **PASS** fix 1: after taking the quiz again the results have no filter on (state, distance) and show the top 10
- **PASS** fix 2: the Puerto Rico caveat matches the data (78 left out for growth or finance firms; 71 for place size, 7 have a band)
- **PASS** fix 3: the worked example shows weight 5 for each of the six factors, still 70.38 and rank 87

- **PASS** fix 4: a strip at the top is kept for the music button (the page starts 52 px down, 42 px on a phone), and the empty header takes no space and no clicks

## Summary
213 of 213 checks passed.
