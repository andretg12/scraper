# scrape Facebook pages by playwright
This app scrapes data from Facebook pages, including the date, number of reactions, number of comments, and number of shares for each post. It then analyzes this data and generates useful insights in the form of graphs. This app can be used to get a quick overview of your competitors' Facebook pages, identify their strengths and weaknesses, and develop strategies to improve your own performance.

## Engineering execution plan

The architecture, dependency-ordered backlog, task acceptance criteria, risk
register, and agent handoff process for the Facebook Group vehicle-listing product
are maintained in [WORKLOG.md](WORKLOG.md).

Here are some of the features of this app:

- **Scrape data from public Facebook pages:** The app collects post engagement metrics from publicly accessible Facebook pages.
- **Analyze data:** The app analyzes the data it scrapes and generates useful insights in the form of graphs. These graphs can be used to track the performance of your competitors' pages over time, identify their strengths and weaknesses, and develop strategies to improve your own performance.
- **Get a quick overview:** The app can be used to get a quick overview of your competitors' Facebook pages. This can be helpful for identifying which pages are performing well and which pages need improvement.

If you are looking for a way to improve your Facebook marketing, this app is a great option. It can help you to track the performance of your competitors' pages, identify their strengths and weaknesses, and develop strategies to improve your own performance.

you can see this video about my app from here,because I have an issue with hosting.
<a href="https://youtu.be/HoF0utqcp5Y">
  <img align="middel" alt="Youtube" width="22px" src="https://cdn.jsdelivr.net/npm/simple-icons@3.13.0/icons/youtube.svg" />
</a>
_____________________

## Technical skills which I used in this project.
- **python and OOP**
- **pandas**
 > To create data frame and clean data.
- **Playwright**
 > To load Facebook pages and scroll for posts.
- **Streamlit**
 > To make web app.
- **Beautiful Soup**
 > To extract data from HTML code

## Project structure

```
src/
  models.py                 # Post and scrape result models
  scraper/
    facebook_scraper.py     # Public scrape_page_posts() API
    page_loader.py          # Playwright browser automation
    content_parser.py       # HTML parsing into structured posts
  reporting.py              # CSV export and Plotly charts
web_app.py                  # Streamlit UI
tests/                      # Parser unit tests
```

Run the app:

```bash
pip install -r requirements.txt
playwright install chromium
streamlit run web_app.py
```

Run tests:

```bash
pytest
```
