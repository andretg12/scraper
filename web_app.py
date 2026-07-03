import streamlit as st

from src.exceptions import ScraperError
from src.reporting import download_data_csv, visualise_data
from src.scraper.facebook_scraper import FacebookScraper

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
st.info("All you need to do is put the URL of a public Facebook page.")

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
        df = scraper.posts_to_dataframe(result.posts)

        if df.empty:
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
