import streamlit as st

from src.exceptions import ScraperError
from src.models import ScrapeStatus
from src.reporting import download_data_csv, scrape_status_message, visualise_data
from src.scraper.facebook_scraper import FacebookScraper
from src.utils.session import has_facebook_session

scraper = FacebookScraper(headless=True)

st.set_page_config("Facebook scraper app", layout="wide")
st.markdown(
  """
### **This app will help you to compare your page or company page with your competitors' page.**

**This app helps you to understand the performance of any Facebook page, in future, this app will help you in any social media platform.**

*All results will show in graphs to make understanding is easy*
"""
)
st.title("Facebook scraper")
st.markdown(
  """
>*By [Eslam Abou-shashaa](https://eslam.tech/)* :wave:

*If you want to connect me, I will be glad to have a conversation with you.*
<a href="https://www.linkedin.com/in/eslamaboushashaa/">
  <img align="middle" alt="Linkedin" width="22px" src="https://cdn.jsdelivr.net/npm/simple-icons@v3/icons/linkedin.svg" />
</a>
""",
  unsafe_allow_html=True,
)

if has_facebook_session():
  st.success("Facebook session loaded — authenticated scraping is enabled.")
else:
  st.warning(
    "No Facebook session file detected. Public scraping may be blocked by login walls. "
    "See the README to add `config/facebook_storage.json`."
  )

st.info("Enter the URL of a public Facebook page to scrape.")

with st.form(key="form"):
  page_url = st.text_input("Put page link.")
  st.text("(Example: https://www.facebook.com/eslamaboushashaa)")
  num_posts = st.number_input("Number of posts to collect", min_value=5, max_value=200, value=50, step=5)
  submit_button = st.form_submit_button(label="Scrape Facebook page")

  if submit_button:
    st.balloons()
    with st.spinner("Scraping the page. This can take a minute..."):
      try:
        result = scraper.scrape_page_posts(page_url, num_posts=int(num_posts))
        diagnostics = result.diagnostics
        level, message = scrape_status_message(diagnostics)

        if level == "error":
          st.error(message)
        elif level == "warning":
          st.warning(message)
        else:
          st.success(message)

        with st.expander("Scrape diagnostics", expanded=diagnostics.status != ScrapeStatus.SUCCESS):
          st.write(
            {
              "status": diagnostics.status.value,
              "html_bytes": diagnostics.html_length,
              "article_elements": diagnostics.article_count,
              "posts_parsed": diagnostics.posts_parsed,
              "posts_skipped": diagnostics.posts_skipped,
              "posts_requested": diagnostics.posts_requested,
              "login_wall_detected": diagnostics.login_wall_detected,
              "session_loaded": diagnostics.session_loaded,
              "scroll_rounds": diagnostics.scroll_rounds,
              "debug_html_path": diagnostics.debug_html_path or "not saved",
            }
          )
          if diagnostics.status == ScrapeStatus.LOGIN_BLOCKED:
            st.markdown(
              """
**How to fix login-blocked scrapes**

1. Log into Facebook in a local browser.
2. Export a Playwright storage file:
   `playwright codegen --save-storage=config/facebook_storage.json https://www.facebook.com`
3. Place the file at `config/facebook_storage.json` or set `FACEBOOK_STORAGE_STATE`.
4. Re-run the scrape.

Enable debug HTML dumps with `SCRAPER_DEBUG=1`.
"""
            )

        df = scraper.posts_to_dataframe(result.posts)

        if df.empty:
          if diagnostics.status not in {
            ScrapeStatus.LOGIN_BLOCKED,
            ScrapeStatus.NO_POSTS,
            ScrapeStatus.PARSE_FAILED,
          }:
            st.warning("No posts were returned for this page.")
        else:
          react_line, comment_line, share_line = visualise_data(df)
          st.dataframe(df)
          col1, col2, _ = st.columns(3)
          col1.metric("Number of posts", len(df))
          col2.metric("Number of all Reacts", int(df["React"].sum()))
          col3, col4, _ = st.columns(3)
          col3.metric("Number of all Comments", int(df["Comment"].sum()))
          col4.metric("Number of all Shares", int(df["Share"].sum()))
          col5, col6, col7 = st.columns(3)
          col5.metric("Maximum Reacts", int(df["React"].max()))
          col6.metric("Maximum Shares", int(df["Share"].max()))
          col7.metric("Maximum Comments", int(df["Comment"].max()))

          with st.expander("Download this data"):
            download_link = download_data_csv(
              df,
              "scrape facebook.csv",
              "Click here to download your data!",
            )
            st.markdown(download_link, unsafe_allow_html=True)

          with st.expander("See React Visualizations"):
            st.plotly_chart(react_line)
          with st.expander("See comment Visualizations"):
            st.plotly_chart(comment_line)
          with st.expander("See Share Visualizations"):
            st.plotly_chart(share_line)
      except ScraperError as exc:
        st.error(str(exc))
      except Exception as exc:
        st.error(f"Unexpected error while scraping: {exc}")
