import pandas as pd
import os

# Helper to extract hour
def get_hour(val):
    try:
        if isinstance(val, list): val = val[0]
        val = str(val).strip()
        # Parse time string which might include AM/PM
        dt = pd.to_datetime(val, format='%I:%M %p', errors='coerce')
        if pd.notna(dt):
            return dt.hour
        
        # Fallback if standard format fails, try simple split assuming 24h or unknown
        return int(val.split(':')[0])
    except:
        return 0

# Function to clean duplicate 'Filtragem' entries from both Operations and Approvals
def clean_ops_and_approvals(row):
    ops = row['Tipo de Operacao']
    approvals = row['Aprovacao']
    
    # Ensure they are lists
    if not isinstance(ops, list): ops = [ops] if pd.notna(ops) else []
    if not isinstance(approvals, list): approvals = [approvals] if pd.notna(approvals) else []

    unique_ops = []
    unique_approvals = []
    seen_filtragem = False
    
    # Use zip to iterate both lists together
    for op, app in zip(ops, approvals):
        op_str = str(op)
        app_str = str(app)
        
        if 'Filtragem' in op_str:
            if not seen_filtragem:
                unique_ops.append(op_str)
                unique_approvals.append(app_str)
                seen_filtragem = True
        else:
            unique_ops.append(op_str)
            unique_approvals.append(app_str)
            
    return pd.Series([', '.join(unique_ops), ', '.join(unique_approvals)])

def group_and_clean_data(df, cols_to_show):
    if df.empty:
        return pd.DataFrame(columns=cols_to_show)

    agg_dict = {}
    if 'Tipo de Operacao' in df.columns:
        agg_dict['Tipo de Operacao'] = lambda x: list(x)
    if 'Aprovacao' in df.columns:
        agg_dict['Aprovacao'] = lambda x: list(x)

    other_cols = [c for c in df.columns if c not in ['Ordem de Producao', 'Tipo de Operacao', 'Aprovacao']]
    for col in other_cols:
        agg_dict[col] = 'first'

    grouped = df.groupby('Ordem de Producao').agg(agg_dict).reset_index()

    # Ensure columns exist
    cols_to_show_local = [c for c in cols_to_show if c in grouped.columns]
    grouped = grouped[cols_to_show_local].copy()
    grouped = grouped.fillna('')

    if not grouped.empty:
        grouped[['Tipo de Operacao', 'Aprovacao']] = grouped.apply(clean_ops_and_approvals, axis=1)

    return grouped

def process_and_generate_report(df_subset, report_title, file_name, all_corrections_columns):
    # Define columns to show
    cols_to_show = ['Ordem de Producao', 'NC', 'Produto', 'Tipo de Operacao', 'Aprovacao']
    
    if df_subset.empty:
        print(f"No data for: {report_title}")
        report_descarga = pd.DataFrame()
        report_shipping = pd.DataFrame()
        report_production = pd.DataFrame()
        corrections = pd.DataFrame(columns=all_corrections_columns)
    else:
        # Corrections found in this subset
        # Exclude 'Descarga' from corrections even if not approved
        corrections = df_subset[
            (df_subset['Aprovacao'] == 'Não') & 
            (~df_subset['Tipo de Operacao'].str.contains('Descarga', na=False))
        ].copy()

        # If 'Materia Prima' is empty, set it to 'Agitação'
        if 'Materia Prima' in corrections.columns:
            corrections['Materia Prima'] = corrections['Materia Prima'].fillna('Agitação')

        # Clean any remaining NaNs
        corrections = corrections.fillna('')

        # Split raw data into categories before grouping
        descarga_mask = df_subset['Tipo de Operacao'].str.contains('Descarga', na=False)
        shipping_mask = df_subset['Tipo de Operacao'].str.contains('Expedição|Envase|Separação', case=False, na=False, regex=True)
        production_mask = ~(descarga_mask | shipping_mask)

        df_descarga_raw = df_subset[descarga_mask].copy()
        df_shipping_raw = df_subset[shipping_mask].copy()
        df_production_raw = df_subset[production_mask].copy()

        # Group each category
        report_descarga = group_and_clean_data(df_descarga_raw, cols_to_show)
        report_shipping = group_and_clean_data(df_shipping_raw, cols_to_show)
        report_production = group_and_clean_data(df_production_raw, cols_to_show)
        
        # Handling column names
        if not report_shipping.empty:
            report_shipping = report_shipping.rename(columns={'NC': 'OP'})
            report_shipping = report_shipping.rename(columns={'Ordem de Producao': 'ORDEM PCP'})
            
        if not report_production.empty:
            report_production = report_production.rename(columns={'NC': 'OP'})
            report_production = report_production.rename(columns={'Ordem de Producao': 'ORDEM PCP'})

        # Special handling for Descarga table
        if not report_descarga.empty:
             #report_descarga = report_descarga.rename(columns={'Ordem de Producao': 'NC'})
            report_descarga = report_descarga.rename(columns={'Ordem de Producao': 'ORDEM PCP'})
            report_descarga = report_descarga.drop(columns=['Tipo de Operacao'], errors='ignore')

    html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{report_title}</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 40px;
            color: #333;
            background-color: #f9f9f9;
        }}
        h1 {{
            color: #2c3e50;
            border-bottom: 2px solid #3498db;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #34495e;
            margin-top: 30px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            background-color: white;
            box-shadow: 0 1px 3px rgba(0,0,0,0.2);
            margin-bottom: 20px;
        }}
        th, td {{
            padding: 12px 15px;
            text-align: left;
            border-bottom: 1px solid #e1e1e1;
        }}
        th {{
            background-color: #3498db;
            color: white;
            text-transform: uppercase;
            font-size: 0.85em;
            letter-spacing: 0.05em;
        }}
        tr:hover {{
            background-color: #f1f1f1;
        }}
        .empty-message {{
            font-style: italic;
            color: #7f8c8d;
        }}
        .writing-lines {{
            margin-top: 50px;
        }}
        .writing-lines div {{
            border-bottom: 1px solid #333;
            height: 30px;
            margin-bottom: 10px;
        }}
    </style>
</head>
<body>
    <h1>{report_title}</h1>
    
    <h2>Descargas de Matéria-Prima</h2>
    {report_descarga.to_html(index=False, border=0) if not report_descarga.empty else '<p class="empty-message">Nenhuma descarga encontrada.</p>'}
    
    <h2>Expedição / Envase / Separação</h2>
    {report_shipping.to_html(index=False, border=0) if not report_shipping.empty else '<p class="empty-message">Nenhuma expedição, envase ou separação encontrada.</p>'}
    
    <h2>Resumo de Produção</h2>
    {report_production.to_html(index=False, border=0) if not report_production.empty else '<p class="empty-message">Nenhuma produção encontrada.</p>'}
    
    <h2>Correções</h2>
"""

    if not corrections.empty:
        correction_cols = ['Ordem de Producao', 'NC', 'Produto', 'Motivo da Correção ', 'Materia Prima', 'Quantidade KG']
        correction_cols = [c for c in correction_cols if c in corrections.columns]
        html_content += corrections[correction_cols].to_html(index=False, border=0)
    else:
        html_content += '<p class="empty-message">Nenhuma correção encontrada.</p>'

    html_content += """
    <div class="writing-lines">
        <h3>Anotações</h3>
        <div></div>
        <div></div>
        <div></div>
        <div></div>
        <div></div>
    </div>

</body>
</html>
"""
    with open(file_name, 'w', encoding='utf-8') as f:
        f.write(html_content)
    print(f"Report generated successfully: {file_name}")
    return f"Report generated successfully: {file_name}"

def generate_daily_reports(file_path, selected_date, progress_callback=None, cancel_event=None):
    if progress_callback: progress_callback(0.1, "Initializing...")
    os.makedirs('reports', exist_ok=True)

    if cancel_event and cancel_event.is_set():
        return "Cancelled"

    if progress_callback: progress_callback(0.2, f"Loading file: {file_path}")
    print(f"Loading file: {file_path}")
    try:
        df = pd.read_excel(file_path)
    except Exception as e:
        print(f"Error reading file: {e}")
        return f"Error reading file: {e}"

    if cancel_event and cancel_event.is_set():
        return "Cancelled"

    if progress_callback: progress_callback(0.4, "Filtering data...")
    # Convert the 'Date' column to datetime and filter for a specific date
    df['Data'] = pd.to_datetime(df['Data'])
    
    # Ensure selected_date is a string or datetime
    filtered_df = df[df['Data'] == selected_date]
    
    if filtered_df.empty:
        print(f"No entries found for date: {selected_date}")
        return f"No entries found for date: {selected_date}"

    # Filter out entries with 'EXTRA' in 'Ordem de Producao'
    filtered_df = filtered_df[~filtered_df['Ordem de Producao'].astype(str).str.contains('EXTRA', na=False)]

    # Drop specified columns
    columns_to_drop = [
        'Densidade', 'Viscosidade', 'PH', 'Cor', 'Odor', 'Aspecto', 'BRIX', 'Umidade/Teor de Solidos', 'Outros',
        'Valor da Materia Prima', 'Custo da Correcao', 'Tempo de Agitacao ',
        'ID', 'Title', 'Status', 'Creator', 'Finished at', 'Created at',
        'Updated at', 'Expired at', 'Overdue'
    ]
    filtered_df = filtered_df.drop(columns=columns_to_drop, errors='ignore')

    # Add Hour to filtered_df for splitting
    if 'Hora Chegada da Amostra' in filtered_df.columns:
        filtered_df['Hour'] = filtered_df['Hora Chegada da Amostra'].apply(get_hour)
    else:
        filtered_df['Hour'] = 0

    if cancel_event and cancel_event.is_set():
        return "Cancelled"

    # Split raw data by Shift
    mask_s1 = filtered_df['Hour'] < 14
    df_s1 = filtered_df[mask_s1].copy()
    df_s2 = filtered_df[~mask_s1].copy()

    results = []

    # Process and Generate Report for Shift 1
    if progress_callback: progress_callback(0.6, "Generating Shift 1 report...")
    res1 = process_and_generate_report(df_s1, f"Relatório de Produção - {selected_date} - 1º Turno", f'reports/report{selected_date}_Shift1.html', filtered_df.columns)
    results.append(res1)
    
    if cancel_event and cancel_event.is_set():
        return "Cancelled"

    # Process and Generate Report for Shift 2
    if progress_callback: progress_callback(0.8, "Generating Shift 2 report...")
    res2 = process_and_generate_report(df_s2, f"Relatório de Produção - {selected_date} - 2º Turno", f'reports/report{selected_date}_Shift2.html', filtered_df.columns)
    results.append(res2)
    
    if progress_callback: progress_callback(1.0, "Reports generated successfully.")
    return "\n".join(results)

if __name__ == "__main__":
    import sys
    # Default behavior for testing or direct execution
    file = 'data/new_report_01-26-2026.xlsx'
    date = '2026-01-19'
    generate_daily_reports(file, date)


