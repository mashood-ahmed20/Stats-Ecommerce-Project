# E-Commerce Customer Behavior

A small e-commerce analytics dashboard. It turns two public UCI datasets into
plain-language answers for a shop owner: who the customers are, how likely a
visitor is to buy, where shoppers drop off, which orders get cancelled, which
products sell together, and what the numbers actually mean.

Everything runs on your own computer. Nothing is uploaded anywhere.

---

## Quick start

### Windows

Double-click **run.bat**.

### macOS and Linux

    ./run.sh

The first run does everything automatically:

1. creates a private Python environment (`.venv`),
2. installs the packages in `requirements.txt`,
3. downloads the two datasets if they are missing,
4. cleans the data and trains the two models,
5. starts the app and opens your browser.

The first run takes a few minutes. Later runs start in seconds.

Close the terminal window to stop the app.

### What you need

* Python 3.10 or newer. On Windows, tick "Add Python to PATH" during install.
* An internet connection on the first run only, to download the datasets and
  the Python packages.
* The built frontend (`frontend/dist`) is already included, so Node.js is
  **not** required just to run the app.

The app picks the first free port from 8000 upwards and prints the address, for
example http://127.0.0.1:8000. If 8000 is busy it uses 8001, and so on.

---

## The seven pages

| Page | Question it answers |
| --- | --- |
| **Dashboard** | How is the shop doing overall? |
| **Customer Groups** | Who are my customers, and who are the best ones? |
| **Buy Chance** | How likely is this website visitor to buy? |
| **Lost Carts** | At which step do shoppers leave? |
| **Return Risk** | How likely is this order to be cancelled? |
| **Bought Together** | Which products should I sell as a set? |
| **Insights** | What do these numbers actually mean? |

Two of the pages are interactive calculators rather than fixed charts:

* **Buy Chance** and **Return Risk** have a form. Change the values and the
  page shows the predicted probability as a gauge plus a plain-English
  sentence. The form is pre-filled with a typical example so it works the
  moment the page opens.
* **Insights** has three small calculators (binomial, Poisson, Bayes) so you
  can try the probability ideas on your own numbers.

---

## The data

| Dataset | Used for | Rows in the app |
| --- | --- | --- |
| Online Retail (UCI 352) | customers, lost carts, return risk, product pairs | 106,304 order lines |
| Online Shoppers Purchasing Intention (UCI 468) | buy chance | 12,330 website visits |

The charts use a sample of 1,000 customers taken from the full 541,909-row
file, which keeps the project small enough to carry around. The **Find a
customer** box on the Customer Groups page is the exception: it is pre-computed
for all 4,338 customers with completed orders in the full file (scored against
the sample's quartile cut-offs), so any customer number in the dataset works.

Citations are shown in the footer of the app and at the bottom of this file.

---

## Project layout

    ecommerce-customer-behavior/
      run.bat / run.sh        one-click launcher
      dev.bat                 development mode (hot reload, two windows)
      build_exe.bat           build a single Windows executable
      launcher.py             finds a free port, starts the server, opens a browser
      requirements.txt        pinned Python packages
      backend/
        config.py             all paths and constants
        data_prep.py          raw data -> cleaned data
        train.py              trains the models, writes the result files
        stats_module.py       the statistics behind the Insights page
        main.py               the FastAPI app
        scripts/download_data.py
        data/raw/             downloaded source data
        data/clean/           cleaned data (.csv.gz)
        models/               buy_chance.joblib, return_risk.joblib
        results/              pre-computed JSON the pages read
      frontend/
        src/                  React source
        dist/                 built files served by the backend

---

## How it works

All the heavy work happens **once**, in `train.py`. It cleans the data, trains
both models and writes every chart's numbers to `backend/results/*.json`.

When the app starts, `main.py` loads those JSON files and the two saved models
into memory. Every page request is then a fast lookup, and the two prediction
forms call the models directly. This is why the app starts quickly and stays
responsive.

The backend serves the built frontend from the same port, so the browser only
ever talks to one address.

### Rebuilding from scratch

    python backend/scripts/download_data.py   # only if raw data is missing
    python backend/data_prep.py               # raw -> clean
    python backend/train.py                   # clean -> models + results

The data files are gzip-compressed so the whole project stays under the 30 MB
data budget. pandas reads `.csv.gz` transparently, so no extra step is needed.

---

## Development mode

Use this when you are changing the code and want the pages to reload
automatically.

    dev.bat

This opens two windows:

* the API on http://127.0.0.1:8000 (with hot reload),
* the Vite dev server on http://127.0.0.1:5173.

Open the second address. Vite forwards every `/api` call to the backend, so
you do not need to configure anything.

Node.js is only needed for development. To rebuild the frontend after a change:

    cd frontend
    npm install        # first time only
    npm run build

The result goes to `frontend/dist`, which is what `run.bat` serves.

---

## Building a single executable

    build_exe.bat

This uses PyInstaller to produce `dist_exe\EcommerceCustomerBehavior.exe`, which needs no
Python on the machine that runs it. Run `run.bat` at least once first so the
models and results exist. The executable is large (often 200-400 MB) and the
first launch takes 15-30 seconds while it unpacks.

---

## Troubleshooting

**"Python was not found"**
Install Python 3.10 or newer from https://python.org and tick
"Add Python to PATH", then run the launcher again.

**The browser does not open**
The server prints its address. Copy it into your browser by hand.

**"We could not reach the server"**
The page is open but the backend is not running. Start `run.bat` again.

**The first run fails while downloading the data**
`download_data.py` tries a fast mirror first and falls back to the UCI archive.
If both are unreachable, download `Online Retail.xlsx` and
`online_shoppers.csv` by hand into `backend/data/raw/` and run the launcher
again.

**The app starts on port 8001 or higher**
Something else is already using the lower port. This is normal; just use the
address that was printed.

**A model fails to load**
The saved `.joblib` files only load with the scikit-learn version they were
trained with. That is why `requirements.txt` pins every version. Delete
`.venv` and run the launcher again to reinstall the exact versions.

---

## Notes and limits

* **Cancellations are used as a stand-in for returns.** The Online Retail data
  records cancellations, not returns, so the Return Risk page predicts the
  chance that an order line is cancelled. The page says so on screen.
* **Lost carts are built from website visits, not real cart clicks.** The
  Online Shoppers data has no cart events, so the funnel is inferred from how
  far a session got. The page says so on screen too.
* **The customer sample is not the whole shop.** 1,000 customers were sampled
  from the full file, so the totals and charts on screen are the sample's
  totals. The Customer Groups search box covers every customer in the file
  (4,338 with completed orders), but the extra customers are scored against
  the sample's quartile cut-offs so their groups stay comparable. A further 33
  customers in the file only ever cancelled, so they have no group to show.

---

## Data citations

* Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository.
  https://doi.org/10.24432/C5BW33
* Sakar, C. & Kastro, Y. (2018). *Online Shoppers Purchasing Intention Dataset*
  [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5F88Q
