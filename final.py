import streamlit as st
import pandas as pd

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="BakeryOS - Smart Production", layout="wide")

# --- PROFESSIONAL STYLING ---
st.markdown("""
    <style>
    .main { background-color: #f8f9fa; }
    .stMetric { background-color: white; padding: 15px; border-radius: 10px; box-shadow: 1px 1px 3px rgba(0,0,0,0.1); }
    </style>
    """, unsafe_allow_html=True)

# --- 1. MEMORY (SESSION STATE) ---
if 'inventory' not in st.session_state:
    st.session_state['inventory'] = {
        "Bread Flour": 50000, "Pastry Flour": 20000, "Water": 100000,
        "Yeast": 500, "Sugar": 5000, "Salt": 2000,
        "Butter": 10000, "Milk": 5000, "Levain": 2000
    }

# Default Recipes
DEFAULT_RECIPES = {
    "New York Bagel": {"Bread Flour": 120, "Water": 70, "Yeast": 2, "Sugar": 5, "Salt": 3},
    "Croissant": {"Pastry Flour": 90, "Butter": 60, "Milk": 30, "Sugar": 10, "Yeast": 3},
    "Sourdough Loaf": {"Bread Flour": 450, "Water": 350, "Salt": 10, "Levain": 90}
}

if 'recipes' not in st.session_state:
    st.session_state['recipes'] = DEFAULT_RECIPES

# --- SIDEBAR (FILE UPLOAD) ---
st.sidebar.title("🍞 BakeryOS")
st.sidebar.caption("v2.2 - Live Stock Tracking")

st.sidebar.markdown("---")
st.sidebar.subheader("📂 Data Integration")
uploaded_file = st.sidebar.file_uploader("Upload Recipe Excel File", type=["xlsx", "csv"])

if uploaded_file:
    try:
        if uploaded_file.name.endswith('.csv'):
            df_upload = pd.read_csv(uploaded_file)
        else:
            df_upload = pd.read_excel(uploaded_file)
        
        if 'Product' in df_upload.columns and 'Ingredient' in df_upload.columns:
            new_recipes = {}
            new_items_count = 0
            
            for product in df_upload['Product'].unique():
                temp_df = df_upload[df_upload['Product'] == product]
                ing_dict = dict(zip(temp_df['Ingredient'], temp_df['Amount_g']))
                new_recipes[product] = ing_dict
                
                # --- LOGIC: New items start at 0 stock ---
                for ing in temp_df['Ingredient'].unique():
                    if ing not in st.session_state['inventory']:
                        st.session_state['inventory'][ing] = 0  
                        new_items_count += 1
            
            st.session_state['recipes'] = new_recipes
            
            if new_items_count > 0:
                st.sidebar.warning(f"⚠️ {new_items_count} new ingredients identified. Stock is set to 0. Please restock in 'Inventory Management'.")
            else:
                st.sidebar.success("✅ Recipes updated successfully.")
        else:
            st.sidebar.error("Error: Columns must be 'Product', 'Ingredient', 'Amount_g'.")
            
    except Exception as e:
        st.sidebar.error(f"Could not read file: {e}")

menu = st.sidebar.radio("Menu", ["Production & AI Guard", "Inventory Management"])

# --- TAB 1: PRODUCTION ---
if menu == "Production & AI Guard":
    st.title("🏭 Smart Production Line")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("1. Plan Batch")
        recipes = st.session_state['recipes']
        if recipes:
            product = st.selectbox("Select Product", list(recipes.keys()))
            qty = st.number_input("Quantity (Units)", min_value=1, value=50)
        else:
            st.warning("No recipes found.")
            product = None
        
    with col2:
        st.subheader("2. AI Analysis")
        
        if product:
            ingredients_needed = recipes[product]
            stock = st.session_state['inventory']
            
            can_bake = True
            limiting_factor = None
            max_possible = 999999
            report_data = []
            
            for ing, amount in ingredients_needed.items():
                total_needed = amount * qty
                available = stock.get(ing, 0)
                status = "✅ OK"
                
                if total_needed > available:
                    can_bake = False
                    status = "❌ LOW STOCK"
                    limiting_factor = ing
                
                if amount > 0:
                    if available == 0:
                        possible = 0
                    else:
                        possible = int(available / amount)
                    
                    if possible < max_possible:
                        max_possible = possible

                report_data.append({
                    "Ingredient": ing, 
                    "Per Unit (g)": amount, 
                    "Total Needed (g)": total_needed, 
                    "In Stock (g)": available,
                    "Status": status
                })

            if can_bake:
                st.success(f"✅ **AI Guard Approved:** You have enough inventory for {qty} {product}s.")
                st.dataframe(pd.DataFrame(report_data))
                
                if st.button("🖨️ Start Production (Deduct Stock)"):
                    for item in report_data:
                        ing_name = item["Ingredient"]
                        usage = item["Total Needed (g)"]
                        if ing_name in st.session_state['inventory']:
                            st.session_state['inventory'][ing_name] -= usage
                    st.balloons()
                    st.success("Production order sent to kitchen. Inventory updated.")
                    st.rerun()
            else:
                st.error(f"🛑 **AI Guard Blocked:** Insufficient Inventory!")
                st.warning(f"CRITICAL ALERT: You are out of **{limiting_factor}** (Stock: {stock.get(limiting_factor,0)}g). Maximum possible production: **{max_possible}** units.")
                st.dataframe(pd.DataFrame(report_data))
                
                if max_possible > 0:
                    if st.button(f"📉 Auto-Adjust to Max ({max_possible} Units)"):
                        st.info(f"Please adjust quantity to {max_possible}.")

# --- TAB 2: INVENTORY ---
elif menu == "Inventory Management":
    st.title("📦 Live Warehouse & Purchasing")
    
    # TOP PANEL: ADD STOCK
    with st.expander("➕ Restock / Purchasing (Manual)", expanded=True):
        c1, c2, c3 = st.columns([2, 2, 1])
        all_ingredients = list(st.session_state['inventory'].keys())
        
        selected_ing = c1.selectbox("Select Ingredient", all_ingredients)
        add_amount = c2.number_input("Amount to Add (kg)", min_value=1, value=10)
        
        if c3.button("Add to Stock"):
            # Convert kg to g
            st.session_state['inventory'][selected_ing] += (add_amount * 1000)
            st.success(f"{add_amount} kg {selected_ing} added to inventory!")
            st.rerun()

    # BOTTOM PANEL: TABLE
    st.subheader("Current Inventory Levels")
    stock = st.session_state['inventory']
    df = pd.DataFrame(list(stock.items()), columns=["Ingredient", "Quantity (g)"])
    df["Quantity (kg)"] = df["Quantity (g)"] / 1000
    st.dataframe(df, use_container_width=True)