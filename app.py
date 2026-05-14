import streamlit as st
import pandas as pd
import networkx as nx
from pyvis.network import Network
import streamlit.components.v1 as components
import io
import tempfile
import os

st.set_page_config(page_title="Shortest Path Finder", layout="wide", page_icon="🗺️")

def build_graph_from_df(df):
    """
    Builds a directed NetworkX graph from a dataframe.
    Adds a single edge for 'Directed' and two edges for 'Undirected'.
    """
    G = nx.DiGraph()
    for _, row in df.iterrows():
        source = row.get('Source')
        target = row.get('Target')
        weight = row.get('Weight')
        edge_type = str(row.get('Type', 'Directed')).strip().lower()
        
        G.add_edge(source, target, Weight=weight)
        if edge_type == 'undirected':
            G.add_edge(target, source, Weight=weight)
    return G

def compute_shortest_paths(df):
    """
    Computes all-pairs shortest paths using Dijkstra's algorithm via NetworkX.
    Expects df to have 'Source', 'Target', 'Weight', and 'Type' columns.
    """
    # Create directed graph based on edge types
    G = build_graph_from_df(df)
    
    results = []
    
    # Compute shortest path from all nodes to all other nodes
    # nx.all_pairs_dijkstra returns a generator of tuples: (source, (distances, paths))
    for source, (distances, paths) in nx.all_pairs_dijkstra(G, weight='Weight'):
        for target, distance in distances.items():
            if source != target: # Skip path to itself
                path_str = " -> ".join(map(str, paths[target]))
                results.append({
                    "Start Vertex & Target Vertex": f"{source} to {target}",
                    "Length of the Shortest Path": distance,
                    "The Corresponding Path": path_str
                })
                
    return pd.DataFrame(results)

def generate_graph_html(df, view_mode="Default"):
    """
    Generates an interactive HTML representation of the graph using PyVis.
    """
    G = build_graph_from_df(df)
    
    mapping_dict = None
    color_dict = None
    if view_mode == "Numbered Nodes":
        nodes = list(G.nodes())
        mapping_dict = {str(node): str(i+1) for i, node in enumerate(nodes)}
        G = nx.relabel_nodes(G, {node: str(i+1) for i, node in enumerate(nodes)})
    elif view_mode == "Colored Nodes":
        nodes = list(G.nodes())
        colors = ["#E6194B", "#3CB44B", "#FFE119", "#4363D8", "#F58231",
                  "#911EB4", "#46F0F0", "#F032E6", "#BCF60C", "#FABEBE",
                  "#008080", "#E6BEFF", "#9A6324", "#FFFAC8", "#800000",
                  "#AAFFC3", "#808000", "#FFD8B1", "#000075", "#808080"]
        color_dict = {str(node): colors[i % len(colors)] for i, node in enumerate(nodes)}
        
    # Initialize pyvis Network
    net = Network(height='600px', width='100%', directed=True, bgcolor="#222222", font_color="white")
    net.from_nx(G)
    
    if view_mode == "Numbered Nodes":
        rev_map = {v: k for k, v in mapping_dict.items()}
        for node in net.nodes:
            node['title'] = f"Original Name: {rev_map.get(str(node['id']), str(node['id']))}"
    elif view_mode == "Colored Nodes":
        for node in net.nodes:
            original_name = str(node['id'])
            node['title'] = f"Original Name: {original_name}"
            node['label'] = " " # Empty label
            node['color'] = color_dict.get(original_name, "#97C2FC")
    else:
        for node in net.nodes:
            node['title'] = str(node['id'])

    # Configure the network for a more modern look
    net.set_options(f"""
    var options = {{
      "nodes": {{
        "shape": "circle",
        "font": {{
          "color": "white",
          "size": 16,
          "face": "Helvetica Neue, Helvetica, Arial, sans-serif"
        }},
        "color": {{
          "border": "#2B7CE9",
          "background": "#97C2FC",
          "highlight": {{
            "border": "#2B7CE9",
            "background": "#D2E5FF"
          }},
          "hover": {{
            "border": "#2B7CE9",
            "background": "#D2E5FF"
          }}
        }},
        "borderWidth": 2,
        "shadow": true
      }},
      "edges": {{
        "color": {{
          "inherit": true
        }},
        "smooth": {{
          "enabled": true,
          "type": "dynamic",
          "roundness": 0.5,
          "forceDirection": "none"
        }},
        "font": {{
          "size": 14,
          "align": "horizontal",
          "color": "#ffffff",
          "strokeWidth": 0
        }}
      }},
      "physics": {{
        "enabled": true,
        "forceAtlas2Based": {{
          "gravitationalConstant": -50,
          "centralGravity": 0.01,
          "springLength": 100,
          "springConstant": 0.08
        }},
        "minVelocity": 0.75,
        "solver": "forceAtlas2Based"
      }}
    }}
    """)
    
    # Add weight labels to edges for visualization
    for edge in net.edges:
        edge['label'] = str(edge.get('Weight', ''))
        
    # Save graph to a temporary file and read its content to pass to Streamlit
    with tempfile.NamedTemporaryFile(delete=False, suffix='.html') as tmp:
        net.save_graph(tmp.name)
        with open(tmp.name, 'r', encoding='utf-8') as f:
            html = f.read()
    os.remove(tmp.name)
    
    if view_mode == "Colored Nodes":
        return html, color_dict
    return html, mapping_dict

def convert_df_to_excel(df):
    """
    Converts a pandas DataFrame to an Excel file in memory.
    """
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Shortest Paths')
        worksheet = writer.sheets['Shortest Paths']
        
        # Auto-adjust columns width
        from openpyxl.utils import get_column_letter
        for idx, col in enumerate(df.columns):
            # Find the max length of the column data or the column name itself
            max_len = max(df[col].astype(str).map(len).max(), len(str(col)))
            # Openpyxl columns are 1-indexed, get the letter
            col_letter = get_column_letter(idx + 1)
            worksheet.column_dimensions[col_letter].width = max_len + 2

    processed_data = output.getvalue()
    return processed_data

def main():
    st.title("Shortest Path Finder")
    st.markdown("""
    Upload an Excel file or enter your data manually to define your network's edges, weights, and connection types. 
    This tool will visualize the graph and calculate the shortest paths between all pairs of vertices using Dijkstra's Algorithm.
    
    **Required Data Format:**
    Your data must contain at least the following columns: `Source`, `Target`, `Weight`, and `Type`.
    - The `Type` column should contain either "Directed" or "Undirected".
    """)

    # Sidebar for data input
    with st.sidebar:
        st.header("1. Input Data")
        input_method = st.radio("Choose input method:", ("Upload Excel", "Manual Entry"))
        
        uploaded_file = None
        df_manual = None
        
        if input_method == "Upload Excel":
            uploaded_file = st.file_uploader("Choose an Excel file (.xlsx)", type=['xlsx'])
        else:
            st.markdown("Enter your data below:")
            # Create a default empty dataframe with required columns
            default_df = pd.DataFrame([{"Source": "A", "Target": "B", "Weight": 1.0, "Type": "Directed"}])
            df_manual = st.data_editor(default_df, num_rows="dynamic", key="data_editor")

    df = None
    if input_method == "Upload Excel" and uploaded_file is not None:
        try:
            df = pd.read_excel(uploaded_file)
        except Exception as e:
            st.error("❌ An error occurred while reading the file.")
            st.error(f"Error Details: {str(e)}")
    elif input_method == "Manual Entry" and df_manual is not None:
        # Clean the manual entry dataframe (remove rows where Source or Target is empty)
        df_clean = df_manual.dropna(subset=['Source', 'Target'])
        df_clean = df_clean[(df_clean['Source'].astype(str).str.strip() != "") & (df_clean['Target'].astype(str).str.strip() != "")]
        if not df_clean.empty:
            df = df_clean

    if df is not None:
        try:
            # Check for required columns
            required_columns = {'Source', 'Target', 'Weight', 'Type'}
            if not required_columns.issubset(df.columns):
                missing = required_columns - set(df.columns)
                st.error(f"Data is missing required columns: {', '.join(missing)}.")
                st.warning("Please ensure your data has 'Source', 'Target', 'Weight', and 'Type' columns.")
                return

            st.success("Data validated successfully!")
            
            # Create Tabs for better UI organization
            tab1, tab2, tab3 = st.tabs(["Raw Data", "Graph", "Results"])
            
            with tab1:
                st.subheader("Uploaded Network Data")
                st.dataframe(df, use_container_width=True)
                
            with tab2:
                view_mode = st.radio("Graph View Mode:", ("Default", "Numbered Nodes", "Colored Nodes"), horizontal=True)

                with st.spinner("Generating visualization..."):
                    graph_html, view_dict = generate_graph_html(df, view_mode=view_mode)
                    
                    if view_mode in ["Numbered Nodes", "Colored Nodes"] and view_dict:
                        col1, col2 = st.columns([3, 1])
                        with col1:
                            components.html(graph_html, height=620)
                        with col2:
                            st.markdown("### Legend")
                            if view_mode == "Numbered Nodes":
                                legend_df = pd.DataFrame({
                                    "Number": [v for k, v in view_dict.items()],
                                    "Original Name": [k for k, v in view_dict.items()]
                                })
                                st.dataframe(legend_df, hide_index=True, use_container_width=True)
                            else: # Colored Nodes
                                legend_df = pd.DataFrame({
                                    "Color": [v for k, v in view_dict.items()],
                                    "Original Name": [k for k, v in view_dict.items()]
                                })
                                
                                def color_swatch(val):
                                    return f'background-color: {val}; color: {val};'
                                
                                styled_df = legend_df.style.map(color_swatch, subset=['Color'])
                                st.dataframe(styled_df, hide_index=True, use_container_width=True)
                    else:
                        components.html(graph_html, height=620)
                    
            with tab3:
                st.subheader("All-Pairs Shortest Paths (Dijkstra)")
                with st.spinner("Calculating shortest paths..."):
                    results_df = compute_shortest_paths(df)
                    
                if results_df.empty:
                    st.info("No paths could be computed. Please check your network connectivity.")
                else:
                    st.dataframe(
                        results_df, 
                        use_container_width=True,
                        column_config={
                            "Length of the Shortest Path": st.column_config.Column(alignment="center")
                        }
                    )
                    
                    st.markdown("### Export Results")
                    excel_data = convert_df_to_excel(results_df)
                    st.download_button(
                        label="Download Results as Excel",
                        data=excel_data,
                        file_name="shortest_paths_results.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )

        except Exception as e:
            st.error("❌ An error occurred while processing the file.")
            st.error(f"Error Details: {str(e)}")

if __name__ == "__main__":
    main()
