# Google Play Store Analysis
Analysing and finding useful insights from Google Play Store Dataset

**Task 1** 
- Ranking app categories:  
I built a heatmap to compare **10 categories** on six measures, including ratings, installs and 
reviews. I ranked the categories using their combined score. 
Family ranked first. Its 17 listings accounted for **109.85 million** reported installs, over three 
times the **32.97 million** for 18 Game listings. Education ranked second, but only one Education 
app qualified. Its score tells us about that listing. A broader comparison would need more Education apps. 

**Task 2**
 - Exploring categories and app types 
I built a sunburst chart for five categories. The inner ring shows each category's share of reported 
installs. The outer ring splits that share between free and paid apps. 
Family had the largest slice at **39.2%** of reported installs. Free apps made up **99.84%** of that 
slice. Health & Fitness had the smallest share at 6.2%, yet its rating was higher than Family's 
**(4.55 versus 4.39)** when apps with more reviews carried more weight.

**Task 3** 
- Comparing free and paid apps 
I used a radar chart to compare **655** free apps with **25** paid apps on six measures. I checked the 
original values to see how large the differences were. 
Free apps averaged 22.23 million reported installs each, about 100 times the paid average of 
221,600. Paid apps had a slightly higher weighted rating (4.53 versus 4.43) and more reviews per 
install on average **(12.44% versus 4.32%)**. The paid group was much smaller, with only **25** paid apps. 

**Task 4** 
- Tracking categories by month 
I grouped each app by its last-update month and built a calendar heatmap. I used the previous 
three monthly totals to estimate the next month. 
Entertainment rose from 100,000 in July to 50 million in August 2018. The September estimate 
fell to **16.7** million because the average also included a quiet June and July. September is a 
forecast. The August figure counts installs reported by apps last updated that month.

**Task 5**   
 - Comparing app size and rating 
I grouped **18** apps by file size and rating. Each hexagon in the chart shows the average reported 
installs for apps in that group. 
Flow Free (11 MB) and Cut the Rope FULL FREE (49 MB) both reported 100 million installs. 
Apps of 24 MB and 82 MB also shared the highest rating, **4.7**. In this small group, very different 
file sizes produced similar results.

**Task 6 :**
  Following install trends over time -
 
 I filtered the data to **139** apps across nine categories and counted each app once. I built three 
views covering 46 months to show monthly totals, running totals and unusual changes.

**Monthly view -**
July and August 2018 accounted for **87.4%** of the total. Dropbox contributed 500 million of 
August's 1.41 billion because its last update fell in August. 

**Cumulative view -**
Photography finished first with **969.5** million reported installs across 39 apps. Productivity 
reached **787.1** million with just 16 apps. Dropbox alone accounted for nearly two-thirds of 
Productivity's total. 

**Growth view -**
Photography rose from 11 million in May to 71 million in June 2018. PhotoWonder contributed 
50 million of June's total. The **545.5%** rise passed both checks for growth above 25% and an 
unusually large jump against earlier months (Z-score above 2). Only 12 of the **414** 
category-months had enough data for both checks. June Photography was the only one flagged.
 
**Summary :**

Family led the broader category ranking, while Photography led the smaller trend study. The 
difference comes from which apps qualified and what each chart measured. In the time-based 
charts, one popular listing could change an entire month: Dropbox explains much of August, and 
PhotoWonder explains much of Photography's June jump.
