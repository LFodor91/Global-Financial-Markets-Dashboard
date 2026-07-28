# 🌍 Global Financial Markets Dashboard

An interactive **Power BI dashboard** for monitoring global financial markets, powered by an automated **Python ETL pipeline** using Yahoo Finance.

The dashboard provides a real-time overview of **stocks, cryptocurrencies, forex, commodities and major global indices** through a clean and interactive interface.

---

## 📊 Dashboard Preview

<img width="1774" height="814" alt="image" src="https://github.com/user-attachments/assets/b6cecd3c-9497-49b2-b827-3017361ad73b" />


---

## ✨ Features

- 📈 Interactive Power BI dashboard
- 🌍 Multi-asset market monitoring
- 📊 Market Capitalization Treemap
- 🚀 Top Gainers & Top Losers
- 📉 Market Breadth indicator
- 🏆 Dynamic Market Leader
- 📌 Asset Type slicer
- 📊 Automatic market statistics
- 🔄 Python-based daily data collection
- ⚡ Interactive filtering across all visuals

---

## 🌐 Supported Asset Classes

- 📈 Stocks
- ₿ Cryptocurrencies
- 💱 Forex
- 🛢 Commodities
- 🌍 Global Indices

---

## 📊 Dashboard Metrics

The dashboard includes:

- Total Assets
- Gainers
- Losers
- Average Daily Change
- Market Breadth
- Market Leader
- Market Capitalization Treemap
- Top Gainers
- Top Losers

---

## 🛠 Technology Stack

### Data Collection

- Python
- yfinance
- pandas
- numpy

### Analytics

- Power BI
- Power Query
- DAX

### Visualization

- Cards
- Treemap
- Bar Charts
- Interactive Slicers

---

## 📂 Project Structure

```text
Global-Financial-Markets-Dashboard
│
├── data
│   ├── companies.csv
│   ├── market_history.csv
│   ├── market_snapshot.csv
│   └── portfolio.csv
│
├── powerbi
│   └── Global Financial Markets.pbix
│
├── scripts
│   └── downloader.py
│
├── screenshots
│
├── README.md
├── requirements.txt
└── .gitignore
```

---

## 🚀 Getting Started

### Clone the repository

```bash
git clone https://github.com/LFodor91/Global-Financial-Markets-Dashboard.git
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Download fresh market data

```bash
python scripts/downloader.py
```

### Open the dashboard

Open:

```text
powerbi/Global Financial Markets.pbix
```

and refresh the data.

---

## 🔮 Future Improvements

- Portfolio tracking
- Watchlist support
- Historical performance comparison
- Economic calendar integration
- Market news integration
- Additional technical indicators

---

## 👨‍💻 Author

**László Fodor**

GitHub:
https://github.com/LFodor91

LinkedIn:
https://www.linkedin.com/in/laszlo-fodor-87267a226/

---

## ⭐ If you like this project

Feel free to leave a ⭐ on the repository!
