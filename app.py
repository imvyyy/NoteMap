# requirements:
# pip install streamlit pytesseract pillow networkx pyvis pdfplumber

import streamlit as st
import pytesseract
from PIL import Image
import networkx as nx
from pyvis.network import Network
import re
import pdfplumber
import tempfile
import os
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# -------- STEP 1: Extract Text --------
def extract_text_from_file(uploaded_file):
    text = ""
    file_type = uploaded_file.name.split(".")[-1].lower()

    if file_type in ["png", "jpg", "jpeg"]:
        image = Image.open(uploaded_file)
        text = pytesseract.image_to_string(image)
    elif file_type == "pdf":
        with pdfplumber.open(uploaded_file) as pdf:
            for page in pdf.pages:
                text += page.extract_text() + "\n"
    elif file_type in ["txt", "md"]:
        text = uploaded_file.read().decode("utf-8")
    else:
        text = "Unsupported file type"
    return text

# -------- STEP 2: Parse Notes into Hierarchy --------
def parse_notes(text):
    lines = text.split("\n")
    hierarchy = {}
    current_section = None

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Detect headings (all caps or numbered)
        if re.match(r"^[A-Z ]+$", line) and len(line.split()) > 1:
            current_section = line.title()
            hierarchy[current_section] = {}
        elif current_section:
            if "-" in line or re.match(r"^\d+\.", line):
                hierarchy[current_section].setdefault("Details", []).append(line.strip("-•1234567890. "))
            else:
                hierarchy[current_section][line] = {}
    return hierarchy

# -------- STEP 3: Build Graph --------
def build_graph(hierarchy):
    G = nx.DiGraph()

    def add_nodes_edges(parent, child_dict):
        for key, value in child_dict.items():
            G.add_edge(parent, key)
            if isinstance(value, dict):
                add_nodes_edges(key, value)
            elif isinstance(value, list):
                for item in value:
                    G.add_edge(key, item)

    for section, content in hierarchy.items():
        G.add_edge("Concept Map", section)
        add_nodes_edges(section, content)

    return G

# -------- STEP 4: Generate HTML Concept Map --------
def generate_concept_map(hierarchy):
    G = build_graph(hierarchy)
    net = Network(height="700px", width="100%", bgcolor="#ffffff", font_color="black")
    net.from_nx(G)

    # Save to temp file
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".html")
    net.save_graph(temp_file.name)
    return temp_file.name

# -------- STREAMLIT UI --------
st.set_page_config(page_title="Concept Map Generator", layout="wide")
st.title("🧠 Concept Map Generator")
st.write("Upload notes (image, PDF, or text file) and generate an interactive concept map.")

uploaded_file = st.file_uploader("Upload your notes", type=["png", "jpg", "jpeg", "pdf", "txt", "md"])

if uploaded_file:
    st.info(f"File uploaded: {uploaded_file.name}")

    with st.spinner("Extracting text..."):
        text = extract_text_from_file(uploaded_file)

    st.subheader("📄 Extracted Text")
    st.text_area("Extracted Notes", text, height=200)

    if st.button("Generate Concept Map"):
        with st.spinner("Creating concept map..."):
            hierarchy = parse_notes(text)
            html_file = generate_concept_map(hierarchy)

        st.success("✅ Concept Map Generated!")
        st.components.v1.html(open(html_file, "r", encoding="utf-8").read(), height=800, scrolling=True)

        # Option to download HTML
        with open(html_file, "rb") as f:
            st.download_button("Download Concept Map (HTML)", f, file_name="concept_map.html")
