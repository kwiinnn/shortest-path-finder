import streamlit as st
import pandas as pd
df = pd.DataFrame({"A": [1, 2, 3], "Length of the Shortest Path": [10, 20, 30]})
st.dataframe(df.style.set_properties(**{'text-align': 'center'}, subset=["Length of the Shortest Path"]))
