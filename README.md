# AssetTracker Pro

AssetTracker Pro is a responsive asset management and booking tracking system built using Python, Flask, Pandas, and SQLite. The application was designed to help businesses manage inventory, track equipment bookings, monitor asset availability, and generate operational analytics through a clean and efficient interface.

The project was inspired by real-world operational challenges faced by SMEs that required a structured and scalable asset tracking solution.

---

## Features

* Inventory management with real-time availability tracking
* Multi-item equipment booking system
* Client information and transaction management
* Rental history and booking records
* Financial tracking for operational contracts
* Analytics and reporting powered by Pandas
* SQLite database integration for persistent storage
* Responsive dark-themed interface built with HTML, CSS, and JavaScript

---

## Technologies Used

* Python
* Flask
* Pandas
* SQLite
* HTML5
* CSS3
* JavaScript

---

## Installation

Install the required dependencies:

```bash id="1f6a2d"
pip install flask pandas
```

---

## Project Structure

```text id="k72ms1"
asset-tracker/
│
├── app.py
├── data/
│   └── database.db
├── templates/
│   ├── inventory.html
│   ├── bookings.html
│   └── reports.html
└── README.md
```

---

## Running the Application

Navigate to the project directory:

```cmd id="x3d81c"
cd C:\Users\Lindo\Desktop\asset-tracker
```

Run the application:

```cmd id="j4k90a"
python app.py
```

Open the application in your browser:

```text id="m29d8q"
http://127.0.0.1:5000
```

---

## GitHub Recommendation

Create a `.gitignore` file to prevent unnecessary files from being uploaded to GitHub:

```text id="t82pa1"
data/
__pycache__/
*.pyc
```

---

## Author

Lindokuhle Nzama
