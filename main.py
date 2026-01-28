import pandas as pd

df = pd.read_excel('d:/Code/Auto Report/data/new_report_01-26-2026.xlsx')

# Convert the 'Date' column to datetime and filter for a specific date
df['Data'] = pd.to_datetime(df['Data'])
selected_date = '2026-01-19'
filtered_df = df[df['Data'] == selected_date]

# Filter out entries with 'EXTRA' in 'ORDEM DE PRODUÇÃO'
filtered_df = filtered_df[~filtered_df['ORDEM DE PRODUÇÃO'].astype(str).str.contains('EXTRA', na=False)]

# Drop specified columns
columns_to_drop = [
    'Densidade', 'Viscosidade', 'PH', 'Cor', 'Odor', 'Aspecto', 'Outros',
    'Valor da Materia Prima ', 'Custo da Correção', 'Tempo de Agitação ',
    'ID', 'Title', 'Status', 'Creator', 'Finished at', 'Created at',
    'Updated at', 'Expired at', 'Overdue'
]
filtered_df = filtered_df.drop(columns=columns_to_drop, errors='ignore')

# Group by 'ORDEM DE PRODUÇÃO' and aggregate
# check if columns exist before aggregating to avoid errors
agg_dict = {}
if 'Tipo de Operação ' in filtered_df.columns:
    agg_dict['Tipo de Operação '] = lambda x: list(x)
if 'Aprovação ' in filtered_df.columns:
    agg_dict['Aprovação '] = lambda x: list(x)
# Keep other columns that might be relevant or take the first one if they are constant per group
# For now, let's keep all columns by aggregating them or just specific ones requested.
# The user asked to "Join each 'ORDEM DE PRODUÇÂO', listing each 'Tipo de Operação' and 'Aprovação' separately"
# This suggests we focus on these. We should probably keep 'Produto' and 'Data' as well.
other_cols = [c for c in filtered_df.columns if c not in ['ORDEM DE PRODUÇÃO', 'Tipo de Operação ', 'Aprovação ']]
for col in other_cols:
    agg_dict[col] = 'first'

grouped_df = filtered_df.groupby('ORDEM DE PRODUÇÃO').agg(agg_dict).reset_index()

# Sort for better readability
# grouped_df = grouped_df.sort_values(by='ORDEM DE PRODUÇÃO')

pd.set_option('display.max_columns', None)
pd.set_option('display.max_colwidth', None)
pd.set_option('display.width', 1000)

cols_to_show = ['ORDEM DE PRODUÇÃO', 'Produto', 'Tipo de Operação ', 'Aprovação ']
# Ensure columns exist in grouped_df
cols_to_show = [c for c in cols_to_show if c in grouped_df.columns]

print("--- Summary Table ---\n")
print(grouped_df[cols_to_show])
print("\n--- Corrections Table ---")

# Filter for rows where 'Aprovação ' is 'Não' and display requested columns
corrections = filtered_df[filtered_df['Aprovação '] == 'Não']
if not corrections.empty:
    correction_cols = ['ORDEM DE PRODUÇÃO', 'Produto', 'Motivo da Correção ', 'Materia Prima ', 'Quantidade  (KG)']
    # Ensure columns exist before printing
    correction_cols = [c for c in correction_cols if c in corrections.columns]


# --- Report Generation ---

# Function to clean duplicate 'Filtragem' entries from both Operations and Approvals
def clean_ops_and_approvals(row):
    ops = row['Tipo de Operação ']
    approvals = row['Aprovação ']
    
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

report_df = grouped_df[cols_to_show].copy()
report_df[['Tipo de Operação ', 'Aprovação ']] = report_df.apply(clean_ops_and_approvals, axis=1)

# Split into 'Descargas', 'Shipping', and 'Production'
# Identify rows where 'Tipo de Operação ' contains 'Descarga'
descarga_mask = report_df['Tipo de Operação '].str.contains('Descarga', na=False)
report_descarga = report_df[descarga_mask].copy()

# Filter remaining for 'Expedição' or 'Envase'
remaining_df = report_df[~descarga_mask]
shipping_mask = remaining_df['Tipo de Operação '].str.contains('Expedição|Envase', case=False, na=False, regex=True)
report_shipping = remaining_df[shipping_mask].copy()
report_production = remaining_df[~shipping_mask]

# For Descargas table: Rename 'ORDEM DE PRODUÇÃO' to 'NC' and hide 'Tipo de Operação '
if not report_descarga.empty:
    report_descarga = report_descarga.rename(columns={'ORDEM DE PRODUÇÃO': 'NC'})
    report_descarga = report_descarga.drop(columns=['Tipo de Operação '], errors='ignore')

html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Relatório de Produção - {selected_date}</title>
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
    <h1>Relatório de Produção - {selected_date}</h1>
    
    <h2>Descargas de Matéria-Prima</h2>
    {report_descarga.to_html(index=False, border=0) if not report_descarga.empty else '<p class="empty-message">Nenhuma descarga encontrada.</p>'}
    
    <h2>Expedição / Envase</h2>
    {report_shipping.to_html(index=False, border=0) if not report_shipping.empty else '<p class="empty-message">Nenhuma expedição ou envase encontrado.</p>'}
    
    <h2>Resumo de Produção</h2>
    {report_production.to_html(index=False, border=0) if not report_production.empty else '<p class="empty-message">Nenhuma produção encontrada.</p>'}
    
    <h2>Correções</h2>
"""

if not corrections.empty:
    correction_cols = ['ORDEM DE PRODUÇÃO', 'Produto', 'Motivo da Correção ', 'Materia Prima ', 'Quantidade  (KG)']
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

output_file = f'd:/Code/Auto Report/reports/report{selected_date}.html'
with open(output_file, 'w', encoding='utf-8') as f:
    f.write(html_content)

print(f"\nReport generated successfully: {output_file}")


