import streamlit as st
import pandas as pd
import plotly.express as px

@st.cache_data
def load_data():
    """Reads the dataset and cleans it."""
    try:
        df = pd.read_excel("WorldCupMatches.xlsx")
    except FileNotFoundError:
        st.error("File 'WorldCupMatches.xlsx' not found. Please ensure it is in the same directory.")
        return pd.DataFrame()
        
    df = df.dropna(subset=['Year'])
    df['Year'] = df['Year'].astype(int)
    
    df = df.fillna('Unknown')
    
    for col in ['Home Team Name', 'Away Team Name']:
        if col in df.columns:
            df[col] = df[col].astype(str)
            
    if 'Home Team Goals' in df.columns and 'Away Team Goals' in df.columns:
        df['Total Goals'] = df['Home Team Goals'] + df['Away Team Goals']
        
    return df

st.set_page_config(page_title="World Cup Data Dashboard", page_icon="⚽", layout="wide")

st.title("⚽ FIFA World Cup Data Analysis")
st.markdown("A professional dashboard for analyzing FIFA World Cup history.")

df = load_data()

if df.empty:
    st.stop()

teams = sorted(list(set(df['Home Team Name'].unique()) | set(df['Away Team Name'].unique())))
cities = sorted(list(df['City'].unique())) if 'City' in df.columns else []

st.sidebar.header("📌 Filters")

years = df['Year'].unique().tolist()
years.sort()

selected_years = st.sidebar.slider(
    "Select Year Range", 
    min_value=min(years), 
    max_value=max(years), 
    value=(min(years), max(years))
)

selected_team = st.sidebar.selectbox("Search & Select Team", ["All"] + teams)

if cities:
    selected_city = st.sidebar.selectbox("Select City", ["All"] + cities)
else:
    selected_city = "All"

filtered_df = df[(df['Year'] >= selected_years[0]) & (df['Year'] <= selected_years[1])]

if selected_team != "All":
    filtered_df = filtered_df[(filtered_df['Home Team Name'] == selected_team) | (filtered_df['Away Team Name'] == selected_team)]
    
if selected_city != "All":
    filtered_df = filtered_df[filtered_df['City'] == selected_city]

st.header("Dashboard Overview")
col1, col2, col3, col4 = st.columns(4)

total_matches = len(filtered_df)
total_goals = filtered_df['Total Goals'].sum() if 'Total Goals' in filtered_df.columns else 0
num_teams_filtered = len(set(filtered_df['Home Team Name'].unique()) | set(filtered_df['Away Team Name'].unique()))
years_covered = filtered_df['Year'].nunique()

col1.metric("Total Matches", total_matches)
col2.metric("Total Goals", int(total_goals))
col3.metric("Number of Teams", num_teams_filtered)
col4.metric("Years Covered", years_covered)

st.markdown("---")

tab1, tab2, tab3 = st.tabs(["📊 Visualizations", "📋 Raw Data", "🔍 Match Analysis"])

with tab1:

    st.header("Data Visualizations")
    
    if filtered_df.empty:
        st.warning("No data matches the selected filters.")
    else:
        col_chart1, col_chart2 = st.columns(2)
        
        with col_chart1:
            st.subheader("Goals Scored per Year")
            if 'Total Goals' in df.columns:
                goals_per_year = filtered_df.groupby('Year')['Total Goals'].sum().reset_index()
                fig_goals = px.line(goals_per_year, x='Year', y='Total Goals', markers=True, title="Total Goals over Years")
                st.plotly_chart(fig_goals, use_container_width=True)
                st.info("💡 **Insight:** This line chart tracks the total number of goals in the selected timeframe, revealing scoring trends over different tournaments.")
            else:
                st.warning("Total Goals data not available.")
                
        with col_chart2:
            st.subheader("Matches per Year")
            matches_per_year = filtered_df['Year'].value_counts().reset_index()
            matches_per_year.columns = ['Year', 'Matches']
            matches_per_year = matches_per_year.sort_values('Year')
            fig_matches = px.bar(matches_per_year, x='Year', y='Matches', title="Matches played per Year")
            st.plotly_chart(fig_matches, use_container_width=True)
            st.info("💡 **Insight:** The bar chart shows the volume of matches played each year, which generally increases as more teams participate.")
            
        col_chart3, col_chart4 = st.columns(2)
        
        with col_chart3:
            st.subheader("Top Teams by Wins")
            if 'Home Team Goals' in df.columns and 'Away Team Goals' in df.columns:
                
                def get_winner(row):
                    if row['Home Team Goals'] > row['Away Team Goals']:
                        return row['Home Team Name']
                    elif row['Home Team Goals'] < row['Away Team Goals']:
                        return row['Away Team Name']
                    else:
                        return 'Draw'
                
                winners = filtered_df.apply(get_winner, axis=1)
                winners = winners[winners != 'Draw']
                top_teams = winners.value_counts().head(10).reset_index()
                top_teams.columns = ['Team', 'Wins']
                
                fig_wins = px.bar(top_teams, x='Team', y='Wins', title="Top 10 Teams by Wins (Filtered Data)", color='Wins')
                st.plotly_chart(fig_wins, use_container_width=True)
                st.info("💡 **Insight:** Displays the top 10 most successful teams based on total match wins across the selected filters.")
            else:
                st.warning("Goal data needed to compute wins is missing.")
                
        with col_chart4:
            st.subheader("Goals Distribution")
            if 'Total Goals' in filtered_df.columns:
                fig_dist = px.histogram(filtered_df, x='Total Goals', nbins=15, title="Distribution of Total Goals per Match")
                st.plotly_chart(fig_dist, use_container_width=True)
                st.info("💡 **Insight:** The histogram reveals the most common total goals scored in a single match.")

with tab2:

    st.header("Raw Data")
    st.dataframe(filtered_df, use_container_width=True)
    

    csv = filtered_df.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Download Filtered Data as CSV",
        data=csv,
        file_name='filtered_worldcup_matches.csv',
        mime='text/csv',
    )
    
with tab3:

    st.header("Match Analysis")
    st.markdown("Analyze specific matches between two selected teams.")
    
    col_team1, col_team2 = st.columns(2)
    with col_team1:
        team1 = st.selectbox("Select Team 1", teams, index=0)
    with col_team2:
        team2 = st.selectbox("Select Team 2", teams, index=1 if len(teams)>1 else 0)
    
    if team1 and team2:
        matchups = df[((df['Home Team Name'] == team1) & (df['Away Team Name'] == team2)) | 
                      ((df['Home Team Name'] == team2) & (df['Away Team Name'] == team1))]
        
        st.write("---")
        if not matchups.empty:
            st.success(f"Found {len(matchups)} match(es) between {team1} and {team2}!")
            for _, row in matchups.iterrows():
                with st.expander(f"🏆 {row['Year']} | {row['Home Team Name']} {row.get('Home Team Goals', '?')} - {row.get('Away Team Goals', '?')} {row['Away Team Name']}"):
                    st.write(f"**Stage:** {row.get('Stage', 'N/A')}")
                    st.write(f"**Stadium:** {row.get('Stadium', 'N/A')}")
                    st.write(f"**City:** {row.get('City', 'N/A')}")
                    st.write(f"**Match Conditions:** {row.get('Win conditions', 'N/A')}")
                    
                    if pd.notna(row.get('Referee')) and row.get('Referee') != 'Unknown':
                        st.write(f"**Referee:** {row.get('Referee')}")
        else:
            st.info(f"No match records found between {team1} and {team2}.")
