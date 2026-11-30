# Guia Avançado de Relatórios Tabulares no Adianti Framework 8.7+

O ecossistema `TTableWriter` fornece uma biblioteca unificada de escrita de tabelas que permite programar o relatório uma única vez e exportar simultaneamente para **HTML**, **PDF**, **Excel (XLS)** e **Word (RTF)**.

---

## 🛠️ 1. Classes de Escrita Disponíveis (`ITableWriter`)

Todas as classes implementam a interface `ITableWriter` (`system/app/lib/reports/ITableWriter.iface.php`):

| Classe | Formato Gerado | Parâmetros do Construtor | Particularidades |
| :--- | :--- | :--- | :--- |
| **`TTableWriterHTML`** | `.html` | `($widths)` | Gera HTML puro com tags `<table>`, CSS inline e compatibilidade total com navegadores. |
| **`TTableWriterPDF`** | `.pdf` | `($widths, $orientation = 'P', $format = 'A4')` | Baseado na biblioteca FPDF. Rápido e leve para relatórios com muitas páginas. Suporta `'P'` (Portrait) e `'L'` (Landscape). |
| **`TTableWriterXLS`** | `.xls` | `($widths)` | Gera planilha compatível com Microsoft Excel e LibreOffice Calc. |
| **`TTableWriterRTF`** | `.rtf` | `($widths, $orientation = 'P', $format = 'A4')` | Documento de texto rico formatado, editável no Word / LibreOffice Writer. |
| **`BTableWriterHtmlPDF`** | `.pdf` | `($widths, $orientation = 'P', $format = 'A4')` | Converte o HTML gerado diretamente para PDF via `Dompdf`. Permite renderização visual mais fiel de fontes e quebras. |

---

## 🎨 2. Paleta de Estilos (`addStyle`)

O método `addStyle()` aceita os seguintes parâmetros:
```php
$tr->addStyle($stylename, $fontface, $fontsize, $fontstyle, $fontcolor, $fillcolor, $border = null);
```
- `$fontstyle`: `''` (normal), `'B'` (negrito), `'I'` (itálico), `'BI'` (negrito e itálico).
- `$fontcolor`: código hexadecimal da fonte (ex: `'#000000'`).
- `$fillcolor`: código hexadecimal do fundo da célula (ex: `'#f0f0f0'`).

### Paleta Padrão Recomendada:
```php
// Título das colunas (cabeçalho da grade)
$tr->addStyle('title', 'Helvetica', '10', 'B', '#ffffff', '#2c3e50');

// Dados - Linha par (fundo cinza bem claro para efeito zebrado)
$tr->addStyle('datap', 'Arial', '9', '', '#000000', '#f8f9fa');

// Dados - Linha ímpar (fundo branco)
$tr->addStyle('datai', 'Arial', '9', '', '#000000', '#ffffff');

// Cabeçalho geral do relatório
$tr->addStyle('header', 'Helvetica', '14', 'B', '#2c3e50', '#eaeded');

// Rodapé de página (data, hora e número da página)
$tr->addStyle('footer', 'Helvetica', '8', 'I', '#7f8c8d', '#f8f9fa');

// Linhas de quebra de grupo / subtotais
$tr->addStyle('break', 'Helvetica', '9', 'B', '#2c3e50', '#e5e7e9');

// Linha de total geral
$tr->addStyle('total', 'Helvetica', '10', 'B', '#000000', '#d5dbdb');
```

---

## 📄 3. Cabeçalhos e Rodapés com Callbacks

Em relatórios PDF e RTF, cabeçalhos e rodapés devem se repetir automaticamente a cada nova página:

```php
// Executado a cada quebra de página no início
$tr->setHeaderCallback(function($table) {
    $table->addRow();
    $table->addCell('Relatório Financeiro de Lançamentos', 'center', 'header', 6);
    $table->addRow();
    $table->addCell('Data',      'center', 'title');
    $table->addCell('Descrição', 'left',   'title');
    $table->addCell('Categoria', 'left',   'title');
    $table->addCell('Cliente',   'left',   'title');
    $table->addCell('Tipo',      'center', 'title');
    $table->addCell('Valor',     'right',  'title');
});

// Executado na base de cada página
$tr->setFooterCallback(function($table) {
    $table->addRow();
    $table->addCell('Emitido em ' . date('d/m/Y H:i:s'), 'right', 'footer', 6);
});
```

---

## 🧮 4. Quebras de Grupo (Subtotais) e Total Geral

Para agrupar dados (ex: por categoria, vendedor ou filial) com subtotais intermediários:

```php
$ultimoGrupo = null;
$subtotal = 0;
$totalGeral = 0;

foreach ($lancamentos as $lancamento) {
    // Detecta mudança de grupo
    if ($ultimoGrupo !== null && $ultimoGrupo !== $lancamento->categoria_nome) {
        // Imprime linha de subtotal do grupo anterior
        $tr->addRow();
        $tr->addCell("Subtotal ({$ultimoGrupo}):", 'right', 'break', 5);
        $tr->addCell('R$ ' . number_format($subtotal, 2, ',', '.'), 'right', 'break');

        $subtotal = 0; // Reinicia subtotal
    }

    $style = $colour ? 'datap' : 'datai';
    $tr->addRow();
    $tr->addCell($lancamento->data,           'center', $style);
    $tr->addCell($lancamento->descricao,      'left',   $style);
    $tr->addCell($lancamento->categoria_nome, 'left',   $style);
    $tr->addCell($lancamento->cliente_nome,   'left',   $style);
    $tr->addCell($lancamento->tipo,           'center', $style);
    $tr->addCell('R$ ' . number_format($lancamento->valor, 2, ',', '.'), 'right', $style);

    $subtotal   += $lancamento->valor;
    $totalGeral += $lancamento->valor;
    $ultimoGrupo = $lancamento->categoria_nome;
    $colour = !$colour;
}

// Imprime subtotal do último grupo
if ($ultimoGrupo !== null) {
    $tr->addRow();
    $tr->addCell("Subtotal ({$ultimoGrupo}):", 'right', 'break', 5);
    $tr->addCell('R$ ' . number_format($subtotal, 2, ',', '.'), 'right', 'break');
}

// Total Geral
$tr->addRow();
$tr->addCell('Total Geral Acumulado:', 'right', 'total', 5);
$tr->addCell('R$ ' . number_format($totalGeral, 2, ',', '.'), 'right', 'total');
```

---

## ⚡ 5. Relatórios sobre Consultas SQL com `TDatabase::getData`

Quando o relatório exigir cruzamento massivo de tabelas ou agregações complexas (`GROUP BY`, `SUM`, `HAVING`) que seriam custosas via objetos Active Record:

```php
TTransaction::open('erpcertificadodigital');
$source = TTransaction::get();

$sql = "
    SELECT 
        c.nome as cliente_nome,
        cid.nome as cidade_nome,
        COUNT(v.id) as total_vendas,
        SUM(v.valor_total) as montante
    FROM cliente c
    INNER JOIN cidade cid ON cid.id = c.cidade_id
    LEFT JOIN venda v ON v.cliente_id = c.id
    WHERE c.dt_cadastro >= :dt_inicio
    GROUP BY c.id, c.nome, cid.nome
    HAVING SUM(v.valor_total) > :valor_minimo
    ORDER BY montante DESC
";

$params = [
    'dt_inicio'    => $data->dt_inicio,
    'valor_minimo' => (float)$data->valor_minimo
];

// Retorna array associativo puro
$rows = TDatabase::getData($source, $sql, null, $params);

if (!empty($rows)) {
    foreach ($rows as $row) {
        $tr->addRow();
        $tr->addCell($row['cliente_nome'], 'left', $style);
        $tr->addCell($row['cidade_nome'],  'left', $style);
        $tr->addCell($row['total_vendas'], 'center', $style);
        $tr->addCell('R$ ' . number_format($row['montante'], 2, ',', '.'), 'right', $style);
    }
}

TTransaction::close();
```
