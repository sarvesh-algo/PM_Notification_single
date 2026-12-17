from __future__ import annotations

from datetime import date, datetime
import os
import tempfile

import pandas as pd
import plotly.express as px
import streamlit as st

from services.trolley_service import (
    get_all_trolleys, get_all_parts, get_dashboard_summary,
    get_due_soon_trolleys, get_overdue_trolleys,
)
from services.trolley_management_service import create_part, create_trolley, update_trolley, deactivate_trolley
from services.maintenance_service import complete_maintenance, get_maintenance_history
from services.export_service import create_excel_export


def _records(rows):
    return [dict(r) for r in rows]


def _as_date(value):
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except (ValueError, TypeError):
        return None


def _fmt(value):
    d = _as_date(value)
    return d.strftime('%d %b %Y') if d else '—'


def _status(value):
    d = _as_date(value)
    if not d:
        return 'Not scheduled'
    delta = (d - date.today()).days
    return 'Overdue' if delta < 0 else ('Due Soon' if delta <= 3 else 'Scheduled')


def _email_stats():
    from database.db_connection import get_connection
    conn = get_connection()
    try:
        today = date.today().isoformat()
        return {
            'sent_today': conn.execute("SELECT COUNT(*) FROM email_logs WHERE notification_date=? AND status='SENT'", (today,)).fetchone()[0],
            'total_sent': conn.execute("SELECT COUNT(*) FROM email_logs WHERE status='SENT'").fetchone()[0],
            'failed': conn.execute("SELECT COUNT(*) FROM email_logs WHERE status='FAILED'").fetchone()[0],
            'last_run': conn.execute("SELECT MAX(notification_date) FROM email_logs").fetchone()[0],
        }
    finally:
        conn.close()


def _notice(message, kind='success'):
    getattr(st, kind)(message)


@st.dialog('Record preventive maintenance')
def _record_pm_dialog(trolley_id):
    records = {r['trolley_id']: r for r in _records(get_all_trolleys())}
    trolley = records.get(trolley_id)
    if not trolley:
        st.warning('This trolley is no longer active.')
        return
    st.caption(f"{trolley['trolley_serial_no']} · {trolley.get('part_name','')} · Current due: {_fmt(trolley.get('next_pm_due'))}")
    with st.form(f'pm_dialog_form_{trolley_id}'):
        completed = st.date_input('Actual completion date', value=date.today(), max_value=date.today())
        by = st.text_input('Performed by')
        remarks = st.text_area('Maintenance remarks', height=90)
        submitted = st.form_submit_button('Save maintenance record', type='primary', use_container_width=True)
    if submitted:
        try:
            result = complete_maintenance(trolley_id, completed, by.strip() or None, remarks.strip() or None)
            st.success(f"Maintenance saved. Next PM due: {_fmt(result['next_due_date'])}")
            st.rerun()
        except Exception as exc:
            st.error(str(exc))


@st.dialog('Add trolley')
def _add_trolley_dialog():
    parts = [p for p in _records(get_all_parts()) if p['is_active']]
    if not parts:
        st.warning('Add a part before creating a trolley.')
        return
    labels = {f"{p['part_name']} · {p.get('part_number') or 'No part number'}": p['part_id'] for p in parts}
    with st.form('dashboard_add_trolley_form', clear_on_submit=True):
        part_label = st.selectbox('Part', list(labels))
        serial = st.text_input('Trolley serial number')
        c1, c2 = st.columns(2)
        responsibility = c1.text_input('Responsibility')
        frequency = c2.number_input('PM frequency (months)', 1, 60, 3)
        c3, c4 = st.columns(2)
        last_done = c3.date_input('Last PM done', value=None)
        next_due = c4.date_input('Next PM due', value=None)
        remark = st.text_area('Remark')
        save = st.form_submit_button('Create trolley', type='primary', use_container_width=True)
    if save:
        try:
            create_trolley(labels[part_label], serial, responsibility, remark, int(frequency), last_done, next_due)
            st.success('Trolley created successfully.')
            st.rerun()
        except Exception as exc:
            st.error(str(exc))


@st.dialog('Add part')
def _add_part_dialog():
    with st.form('dashboard_add_part_form', clear_on_submit=True):
        name = st.text_input('Part name')
        number = st.text_input('Part number')
        save = st.form_submit_button('Create part', type='primary', use_container_width=True)
    if save:
        try:
            create_part(name, number)
            st.success('Part created successfully.')
            st.rerun()
        except Exception as exc:
            st.error(str(exc))


@st.dialog('Edit trolley')
def _edit_trolley_dialog(trolley_id):
    rows = {r['trolley_id']: r for r in _records(get_all_trolleys(include_inactive=True))}
    r = rows.get(trolley_id)
    if not r:
        st.warning('Trolley not found.')
        return
    st.caption(f"{r['trolley_serial_no']} · {r['part_name']}")
    with st.form(f'edit_dialog_{trolley_id}'):
        resp = st.text_input('Responsibility', value=r.get('responsibility') or '')
        freq = st.number_input('Frequency (months)', 1, 60, int(r.get('frequency_months') or 3))
        remark = st.text_area('Remark', value=r.get('remark') or '')
        save = st.form_submit_button('Save changes', type='primary', use_container_width=True)
    if save:
        try:
            update_trolley(trolley_id, resp, remark, int(freq))
            st.success('Trolley updated.')
            st.rerun()
        except Exception as exc:
            st.error(str(exc))
    if r.get('is_active') and st.button('Deactivate trolley', key=f'deactivate_{trolley_id}'):
        try:
            deactivate_trolley(trolley_id)
            st.success('Trolley deactivated.')
            st.rerun()
        except Exception as exc:
            st.error(str(exc))


@st.dialog('Trolley register')
def _register_dialog():
    rows = _records(get_all_trolleys(include_inactive=True))
    query = st.text_input('Search serial, part or part number', key='modal_register_search').lower().strip()
    filtered = [r for r in rows if not query or query in ' '.join(str(r.get(k) or '') for k in ('trolley_serial_no','part_name','part_number')).lower()]
    st.caption(f'{len(filtered)} matching trolley records')
    if filtered:
        df = pd.DataFrame([{'Trolley S/N':r['trolley_serial_no'],'Part':r['part_name'],'Part Number':r.get('part_number'),'Responsibility':r.get('responsibility'),'PM Due':_fmt(r.get('next_pm_due')),'Status':'Inactive' if not r.get('is_active') else _status(r.get('next_pm_due'))} for r in filtered])
        st.dataframe(df, hide_index=True, use_container_width=True, height=390)
        options = {f"{r['trolley_serial_no']} · {r['part_name']}":r for r in filtered}
        selected = st.selectbox('Choose trolley to edit', ['— Select —'] + list(options), key='modal_register_selected')
        if selected != '— Select —' and st.button('Edit selected trolley', type='primary'):
            st.session_state['edit_trolley_id'] = options[selected]['trolley_id']
            st.rerun()


@st.dialog('All overdue maintenance')
def _overdue_dialog():
    rows = _records(get_overdue_trolleys())
    _full_list(rows, 'overdue')


@st.dialog('All trolleys due within 3 days')
def _due_dialog():
    rows = _records(get_due_soon_trolleys())
    _full_list(rows, 'due')


def _full_list(rows, prefix):
    if not rows:
        st.success('No records found. You are all caught up.')
        return
    q = st.text_input('Search trolley or part', key=f'{prefix}_dialog_search').lower().strip()
    rows = [r for r in rows if not q or q in f"{r.get('trolley_serial_no','')} {r.get('part_name','')} {r.get('part_number','')}".lower()]
    data = []
    for r in rows:
        due = _as_date(r.get('next_pm_due'))
        days = (date.today() - due).days if due and prefix == 'overdue' else ((due - date.today()).days if due else None)
        data.append({'Trolley S/N':r['trolley_serial_no'],'Part':r.get('part_name'),'Responsibility':r.get('responsibility'),'Due Date':_fmt(r.get('next_pm_due')),'Days Late' if prefix == 'overdue' else 'Days Left':days})
    st.dataframe(pd.DataFrame(data), hide_index=True, use_container_width=True, height=350)
    opts = {f"{r['trolley_serial_no']} · {r.get('part_name','')}":r['trolley_id'] for r in rows}
    chosen = st.selectbox('Select trolley to record PM', ['— Select —'] + list(opts), key=f'{prefix}_dialog_action')
    if chosen != '— Select —' and st.button('Record PM', type='primary', key=f'{prefix}_dialog_record'):
        st.session_state['record_trolley_id'] = opts[chosen]
        st.rerun()


@st.dialog('PM history')
def _history_dialog():
    rows = _records(get_maintenance_history())
    if not rows:
        st.info('No maintenance records have been logged yet.')
        return
    df = pd.DataFrame(rows)
    query = st.text_input('Search serial, part or technician', key='history_dialog_search').lower().strip()
    if query:
        df = df[df.astype(str).apply(lambda c: c.str.lower().str.contains(query, na=False)).any(axis=1)]
    cols = [c for c in ['actual_completion_date','trolley_serial_no','part_name','part_number','previous_due_date','next_due_date','performed_by','remarks'] if c in df.columns]
    df = df.sort_values('actual_completion_date', ascending=False)
    st.dataframe(df[cols], hide_index=True, use_container_width=True, height=420)


@st.dialog('Import PM workbook')
def _import_dialog():
    st.caption('Import is intended for initial setup. Existing records will not be overwritten.')
    uploaded = st.file_uploader('Choose Excel workbook', type=['xlsx'], key='dashboard_import_file')
    if uploaded and st.button('Import workbook', type='primary'):
        path = None
        try:
            from services.excel_import import import_excel_data
            with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
                tmp.write(uploaded.getvalue())
                path = tmp.name
            result = import_excel_data(path)
            st.success(f"Imported {result['parts_imported']} parts and {result['trolleys_imported']} trolleys.")
            st.rerun()
        except Exception as exc:
            st.error(str(exc))
        finally:
            if path and os.path.exists(path):
                os.remove(path)


@st.dialog('Send PM reminders')
def _reminder_dialog():
    st.warning('This sends real emails to the configured recipients.')
    if st.button('Confirm and send reminders', type='primary', use_container_width=True):
        try:
            from services.notification_service import process_due_notifications
            result = process_due_notifications()
            st.success(f"Sent: {result['sent']} · Failed: {result['failed']} · Skipped: {result['skipped']}")
            if result.get('details'):
                st.dataframe(pd.DataFrame(result['details']), hide_index=True, use_container_width=True)
        except Exception as exc:
            st.error(str(exc))


def _mini_table(rows, mode):
    if not rows:
        st.success('No overdue maintenance. Great work.' if mode == 'overdue' else 'No trolleys due within the next 3 days.')
        return
    for i, r in enumerate(rows[:4]):
        due = _as_date(r.get('next_pm_due'))
        delta = (date.today() - due).days if due and mode == 'overdue' else ((due - date.today()).days if due else 0)
        a,b,c,d = st.columns([1.05,1.45,1.05,1.0])
        a.markdown(f"**{r.get('trolley_serial_no','—')}**")
        b.write(r.get('part_name') or '—')
        c.markdown(f"<span class='{'late' if mode == 'overdue' else 'soon'}'>{delta if mode == 'overdue' else ('Today' if delta == 0 else str(delta)+' days')}</span>", unsafe_allow_html=True)
        if d.button('Mark Done', key=f'{mode}_mark_{r["trolley_id"]}', type='primary'):
            st.session_state['record_trolley_id'] = r['trolley_id']
            st.rerun()
        if i < min(len(rows),4)-1:
            st.markdown('<div class="rowline"></div>', unsafe_allow_html=True)


def show_single_dashboard():
    today = date.today()
    summary = get_dashboard_summary()
    all_trolleys = _records(get_all_trolleys())
    overdue = _records(get_overdue_trolleys())
    due = _records(get_due_soon_trolleys())
    history = _records(get_maintenance_history())
    parts = _records(get_all_parts())
    email = _email_stats()
    active_parts = len({r['part_id'] for r in all_trolleys})

    # Header and global actions
    h, actions = st.columns([1.45, 1.55], vertical_alignment='center')
    with h:
        st.markdown('<div class="dash-title">PM Management Dashboard</div>', unsafe_allow_html=True)
        st.markdown(f"<div class='dash-subtitle'>Preventive maintenance at a glance — every action is one click from here. Last updated: {datetime.now().strftime('%d %b %Y, %H:%M')}</div>", unsafe_allow_html=True)
    with actions:
        x1,x2,x3 = st.columns([1,1,1.25], gap='small')
        if x1.button('⇩  Import Excel', key='header_import', use_container_width=True): st.session_state['open_dialog']='import'
        if x2.button('⇧  Export Report', key='header_export', use_container_width=True): st.session_state['download_report']=True
        if x3.button('✉  Send PM Reminders', key='header_reminders', type='primary', use_container_width=True): st.session_state['open_dialog']='reminders'

    if st.session_state.pop('download_report', False):
        st.download_button('Download Excel report', create_excel_export(), f"PM_Management_Report_{today.isoformat()}.xlsx", 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', key='header_download')

    # KPI row
    kpis = [
        ('Total Active Trolleys', summary['total_active_trolleys'], f'Across {active_parts} parts', 'blue', 'register'),
        ('Due Within 3 Days', summary['due_soon'], f"{sum(_as_date(r.get('next_pm_due')) == today for r in due)} due today", 'amber', 'due'),
        ('Overdue Maintenance', summary['overdue'], 'Requires attention', 'red', 'overdue'),
        ('Completed This Month', summary['completed_this_month'], 'Maintenance records logged', 'green', 'history'),
    ]
    cols = st.columns(4, gap='medium')
    for col,(label,value,hint,color,target) in zip(cols,kpis):
        with col:
            st.markdown(f"<div class='kpi {color}'><div class='kpi-label'>{label}</div><div class='kpi-value'>{value:,}</div><div class='kpi-hint'>{hint}</div></div>", unsafe_allow_html=True)
            if st.button({'register':'Manage Trolleys & Parts →','due':'View Due Soon →','overdue':'View Overdue →','history':'View History →'}[target], key=f'kpi_{target}', use_container_width=True):
                st.session_state['open_dialog'] = {'register':'register','due':'due','overdue':'overdue','history':'history'}[target]

    left,right = st.columns([1.95,1], gap='medium')
    with left:
        with st.container(border=True):
            a,b = st.columns([4,1], vertical_alignment='center')
            a.markdown(f"<div class='panel-head'>Overdue — act now <span class='count redcount'>{len(overdue)} trolleys</span></div>", unsafe_allow_html=True)
            if b.button('See all →', key='all_overdue'): st.session_state['open_dialog']='overdue'
            _mini_table(overdue, 'overdue')
        with st.container(border=True):
            a,b = st.columns([4,1], vertical_alignment='center')
            a.markdown(f"<div class='panel-head'>Due Soon — next 3 days <span class='count ambercount'>{len(due)} trolleys</span></div>", unsafe_allow_html=True)
            if b.button('See all →', key='all_due'): st.session_state['open_dialog']='due'
            _mini_table(due, 'due')
    with right:
        with st.container(border=True):
            st.markdown('<div class="panel-head">Quick Actions</div>', unsafe_allow_html=True)
            a,b = st.columns(2)
            if a.button('＋  Add Trolley', key='quick_add_trolley', use_container_width=True): st.session_state['open_dialog']='add_trolley'
            if b.button('＋  Add Part', key='quick_add_part', use_container_width=True): st.session_state['open_dialog']='add_part'
            if a.button('✓  Record PM', key='quick_record_pm', use_container_width=True):
                active = all_trolleys
                if active: st.session_state['record_trolley_id']=active[0]['trolley_id']
            if b.button('✎  Edit Trolley', key='quick_edit_trolley', use_container_width=True): st.session_state['open_dialog']='register'
            if a.button('◷  PM History', key='quick_history', use_container_width=True): st.session_state['open_dialog']='history'
            if b.button('⚙  Settings', key='quick_settings', use_container_width=True): st.session_state['open_dialog']='settings'
        with st.container(border=True):
            st.markdown('<div class="panel-head">PM Status Distribution</div>', unsafe_allow_html=True)
            status_counts = {'Scheduled':0,'Due Soon':0,'Overdue':0}
            for r in all_trolleys:
                s = _status(r.get('next_pm_due'))
                if s in status_counts: status_counts[s] += 1
            chart_df = pd.DataFrame({'Status':list(status_counts),'Trolleys':list(status_counts.values())})
            chart_df = chart_df[chart_df.Trolleys > 0]
            if not chart_df.empty:
                fig = px.pie(chart_df, names='Status', values='Trolleys', hole=.68, color='Status', color_discrete_map={'Scheduled':'#16A34A','Due Soon':'#F59E0B','Overdue':'#DC2626'})
                fig.update_layout(height=220, margin=dict(l=0,r=0,t=4,b=0), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color='#344054',size=11), legend=dict(orientation='v',y=.5,x=1.0))
                st.plotly_chart(fig, use_container_width=True, config={'displayModeBar':False})
            else: st.caption('No PM schedule data available.')
        with st.container(border=True):
            st.markdown('<div class="panel-head">Email Notifications</div>', unsafe_allow_html=True)
            st.markdown(f"<div class='statline'><span>Last run</span><b>{_fmt(email['last_run']) if email['last_run'] else 'Not run yet'}</b></div><div class='statline'><span>Reminders sent today</span><b>{email['sent_today']}</b></div><div class='statline'><span>Total reminders sent</span><b>{email['total_sent']}</b></div>", unsafe_allow_html=True)
            st.caption(f"Failed deliveries: {email['failed']} · Automatic scheduling is paused.")

    # Dialog dispatch — all overlays leave the dashboard as the single underlying screen.
    dialog = st.session_state.pop('open_dialog', None)
    if dialog == 'import': _import_dialog()
    elif dialog == 'reminders': _reminder_dialog()
    elif dialog == 'add_trolley': _add_trolley_dialog()
    elif dialog == 'add_part': _add_part_dialog()
    elif dialog == 'register': _register_dialog()
    elif dialog == 'overdue': _overdue_dialog()
    elif dialog == 'due': _due_dialog()
    elif dialog == 'history': _history_dialog()
    elif dialog == 'settings':
        @st.dialog('Dashboard settings')
        def _settings():
            st.write(f'Active parts: {active_parts}')
            st.write(f'Active trolleys: {len(all_trolleys)}')
            st.caption('Daily automatic reminders are currently paused. Manual reminder sending remains available.')
        _settings()

    record_id = st.session_state.pop('record_trolley_id', None)
    if record_id: _record_pm_dialog(record_id)
    edit_id = st.session_state.pop('edit_trolley_id', None)
    if edit_id: _edit_trolley_dialog(edit_id)
