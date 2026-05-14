import streamlit as st
import pandas as pd
df = pd.DataFrame({"A": [1, 2, 3], "Length of the Shortest Path": [10, 20, 30]})
st.dataframe(df, column_config={"Length of the Shortest Path": st.column_config.NumberColumn("Length of the Shortest Path", alignment="center")})
