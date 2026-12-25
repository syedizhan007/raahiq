# RaahiQ | Karachi budget pilot
Python 3.12 par project folder mein chalayein.

    python -m pip install -r requirements.txt
    python -m streamlit run app.py


## Example
NIPA → Johar, cash 150, paid 60, reserve 20. Apna hypothetical quote 70 enter karne par reserve ke ilawa zero bachega. R-2 block karne par doosra candidate ek transfer ke saath aata hai. Ye software test hai, actual kiraya nahi. Reviewed price fit pehle, phir risk, unknown aur shortfall. Unknown mein direct pehle aata hai. Har option ka budget alag check karein.

## Data
Karachi/README.txt mein attribution aur source caveats dekhein. Reviewed fares ke liye Karachi/reviewed.csv mein record_id aur exact 1-based boarding aur exit sequence, PKR low/high, ISO date, evidence reference aur reviewed status chahiye. Review ke waqt service, direction, boarding aur applicable fare slab confirm karein. Route sequence badalne se pehle linked fares invalidate karein. 30 din ka cutoff pilot assumption hai. Conflicting prices aur expired rows unknown rehte hain. Field work ke liye field_queue.csv mein trip observations record karein. Personal details mat likhein.

## QA
    python -m unittest discover
    python check_ui.py
    curl -fsSL https://smta.gos.pk/route-map -o smta.html
    python audit.py smta.html

Audit checks source text and file consistency only. Run without Python optimization. No live GPS, arrival times or real-time fares.

## Deployment
Streamlit Community Cloud mein main branch, app.py aur Python 3.12 choose karein. Secrets mein ORS_API_KEY walking ke liye aur FARE_DATABASE_URL managed PostgreSQL ke liye rakhein. Database user ko dedicated schema mein table create aur insert ki permission chahiye. TLS connection istemal karein. PostgreSQL ke baghair pending.sqlite3 sirf local testing ke liye hai. Reports automatic verified nahi hoti. Review se pehle duplicate aur abusive reports check karein. Production mein authenticated intake aur rate limits ki zarurat hogi.
Ek transfer ke liye optional 200–600 m straight-line search hai. Do transfers sirf common stop names par hain. Unverified same-name transfers aur actual road crossings pilot mein check karein. Pink Bus aur rickshaw opt-in hain.
Snapshot adapted from https://github.com/Ubaidrees/raahiq commit 5757527df41bbcdca15c640a21a69b1781082e3b. Original scheduled ping disabled. See Karachi/README.txt for data credits and reuse considerations.
