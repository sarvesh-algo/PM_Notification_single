PM MANAGEMENT DASHBOARD — SINGLE-SCREEN UPDATE

This update replaces the navigation-based/dark dashboard with a single-screen layout based on the supplied reference image:
- Light grey page background and white cards
- Header actions: Import Excel, Export Report, Send PM Reminders
- Four KPI cards
- Overdue and Due Soon tables on the left
- Quick Actions, PM Status Distribution and Email Notifications on the right
- Add/edit/record/list/history/import/reminder actions open modal dialogs instead of changing pages
- No sidebar navigation or tabs

INSTALL
1. Stop Streamlit with Ctrl+C.
2. Back up your local database and .env file.
3. Extract this ZIP over your existing PM_notification project and replace matching source files.
4. Keep your existing .env and database/pm_management.db. Do not overwrite them with files from this package.
5. From the project folder and activated virtual environment run:

   python -m pip install -r requirements.txt
   python -m py_compile app.py views/single_dashboard.py
   streamlit run app.py

IMPORTANT
- Do not rerun the Excel importer if your database already contains the trolley and part records.
- The import dialog is for initial setup and will refuse an import when records already exist.
- Send PM Reminders sends real emails when confirmed. Automatic scheduling remains paused.
- This update has been syntax-checked. It has not been live-tested in your local browser; report any traceback or screenshot for a follow-up fix.
