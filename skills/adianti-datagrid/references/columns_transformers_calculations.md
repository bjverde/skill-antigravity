# Referência: Colunas, Transformers, Cálculos, Agrupamento e UX Avançada (Adianti 8.7+)

> [!NOTE]
> Referência complementar da skill [adianti-datagrid](../SKILL.md) atualizada para o **Adianti Framework 8.7+**, baseada nas seções **4.6.5–4.6.15** do livro e nas classes `TDataGrid` e `TDataGridColumn` v8.7.

---

## 1. Transformers (`setTransformer`) e Estilização (`4.6.11`)

O método `setTransformer($callback)` recebe sempre 3 parâmetros: `($value, $object, $row)`, onde:
- `$value`: valor da coluna na linha atual.
- `$object`: objeto completo da linha (`TRecord` ou `stdClass`).
- `$row`: objeto `TTableRow` do HTML gerado (permite mudar `$row->style`, classes ou buscar elementos filhos).

### Estilizar coluna inteira + destaque condicional de linha
```php
$stock = new TDataGridColumn('stock', 'Estoque', 'right');
$stock->setDataProperty('style', 'font-weight: bold');
$stock->setTransformer(function ($value, $object, $row) {
    $number = number_format((float) $value, 2, ',', '.');
    if ($value > 0) {
        return "<span style='color:blue'>{$number}</span>";
    }
    $row->style = 'background: #FFF9A7';
    return "<span style='color:red'>{$number}</span>";
});
```

### Badges HTML de Status
```php
$col_status->setTransformer(function ($value) {
    $class = ($value === 'S') ? 'success' : 'danger';
    $label = ($value === 'S') ? 'Ativo' : 'Inativo';
    return "<span class='label label-{$class}'>{$label}</span>";
});
```

---

## 2. Colunas Calculadas e Totalização no Rodapé (`4.6.13`)

### Fórmula entre colunas (`=`)
Inicie o nome da coluna com `=` usando `{atributo}` e operadores matemáticos:

```php
$subtotal = new TDataGridColumn('= {amount} * ( {price} - {discount} )', 'Subtotal', 'right');
```

### Reaproveitando um Transformer Monetário + `setTotalFunction()`
Sempre que uma coluna define `setTotalFunction()`, o Adianti adiciona automaticamente uma linha de rodapé (`<tfoot>`) e aplica o mesmo `setTransformer()` da coluna sobre o resultado totalizado.

```php
$format_money = function ($value) {
    if (is_numeric($value)) {
        return 'R$ ' . number_format($value, 2, ',', '.');
    }
    return $value;
};

$price->setTransformer($format_money);
$discount->setTransformer($format_money);
$subtotal->setTransformer($format_money);

// Opção 1 (Adianti 8.7+ — declarativo, sem escrever closure):
// Funções suportadas: 'sum', 'avg', 'count', 'min', 'max'
$subtotal->enableTotal('sum', 'R$ ', 2, ',', '.', true);

// Opção 2 (Closure customizada; 2º arg $apply_transformer = true aplica o transformer da coluna ao total)
$subtotal->setTotalFunction(function ($values) {
    return array_sum((array) $values);
}, true);
```

### Agrupamento de Linhas e Subtotais Nativos (Adianti 8.7+)
Agrupa registros visualmente por uma ou mais colunas com subtotais automáticos:

```php
// Agrupamento simples (1 nível)
$this->datagrid->setGroupColumn('categoria_nome', '<b>Categoria:</b> <i>{categoria_nome}</i>');
$this->datagrid->useGroupTotal(true); // Exibe subtotais das colunas com enableTotal/setTotalFunction

// Agrupamento multinível (Adianti 8.7+)
$this->datagrid->addGroup('estado_nome', 'Estado: ', true, true, true);
$this->datagrid->addGroup('cidade_nome', 'Cidade: ', true, true, true);
```

> [!TIP]
> **Escape HTML/XSS (Adianti 8.7+):** por padrão, se precisar controlar a conversão de entidades HTML em uma coluna (ou na grid inteira), use `$column->enableHtmlConversion()` / `$column->disableHtmlConversion()` ou `$this->datagrid->disableHtmlConversion()`.

---

## 3. Links, Imagens e Barra de Progresso (`4.6.12`, `4.6.14`, `4.6.15`)

### Links internos (sem recarregar a página) e externos (`4.6.12`)
- **Link interno Adianti**: use `generator='adianti'` para abrir outra `TPage`/`TWindow` via AJAX.
- **Link externo**: use `target='_blank'` (ou `target='newwindow'`) e `rel='noopener noreferrer'`.

```php
$email->setTransformer(function ($value) {
    if ($value) {
        $icon = "<i class='far fa-envelope' aria-hidden='true'></i>";
        return "{$icon} <a generator='adianti' href='index.php?class=SingleEmailForm&method=onLoad&email={$value}'>{$value}</a>";
    }
    return $value;
});
```

### Exibição de Imagens (`4.6.14`)
```php
$col_image->setTransformer(function ($image) {
    if ($image) {
        $img = new TImage($image);
        $img->style = 'max-width: 100px';
        return $img;
    }
    return '';
});
```

### Barra de Progresso (`TProgressBar`, `4.6.15`)
```php
$col_percent->setTransformer(function ($percent) {
    $bar = new TProgressBar;
    $bar->setMask('<b>{value}</b>%');
    $bar->setValue($percent);

    if ($percent == 100)     { $bar->setClass('success'); }
    elseif ($percent >= 75)  { $bar->setClass('info'); }
    elseif ($percent >= 50)  { $bar->setClass('warning'); }
    else                     { $bar->setClass('danger'); }

    return $bar;
});
```

---

## 4. Popover, Scroll, Colunas Escondidas, DataTables e Busca Rápida

### Popover Global (com condição opcional no 8.7+) vs. Por Linha (`4.6.1`, `4.6.5`)
- **Global (no `__construct`)**:
  ```php
  $this->datagrid->enablePopover(
      'Detalhes',
      '<b>Código:</b> {id}<br><b>Nome:</b> {name}',
      'top', // popside opcional
      fn($object) => !empty($object->observacao) // $popcondition (Adianti 8.7+)
  );
  ```
- **Customizado por linha (no `onReload`)**:
  ```php
  $row = $this->datagrid->addItem($object);
  $row->popover = 'true';
  $row->popside = 'top'; // top | bottom | left | right
  $row->poptitle = 'Detalhes';
  $row->popcontent = "<table class='popover-table'><tr><td>Nome</td><td>{$object->name}</td></tr></table>";
  ```

### Rolagem Horizontal e Vertical (`4.6.6`, `4.6.7`)
- **Horizontal** (muitas colunas): `$this->datagrid->style = 'min-width: 1400px';` + `$panel->getBody()->style = 'overflow-x:auto;';`.
- **Vertical** (cabeçalho fixo): `$this->datagrid->makeScrollable();` + `$this->datagrid->setHeight(300);`.

### Colunas Auto-Escondidas e DataTables (`4.6.8`, `4.6.9`)
```php
// Auto-hide baseado na largura da tela (múltiplos de 100px)
$col_phone->enableAutoHide(600);
$col_email->enableAutoHide(700);
$col_city->enableAutoHide(800);

// Alternativa: DataTables (esconde colunas excedentes e cria botão '+' expansível)
$this->datagrid->datatable = 'true';
```

### Busca Rápida Client-Side (`enableSearch`) e Busca por Coluna (8.7+)
Ideal quando todos os registros já estão carregados em tela (sem paginação no banco):

```php
$input_search = new TEntry('input_search');
$input_search->placeholder = _t('Search');
$input_search->setSize('100%');

// Filtra instantaneamente no navegador pelas colunas informadas
$this->datagrid->enableSearch($input_search, 'code, name, city, state');

// Adianti 8.7+: habilita campo de busca individual no cabeçalho de uma coluna específica
$column_name->enableSearch();

$panel = new TPanelGroup('Listagem');
$panel->addHeaderWidget($input_search);
$panel->add($this->datagrid)->style = 'overflow-x:auto';
```
