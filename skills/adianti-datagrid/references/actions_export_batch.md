# Referência: Exportação (CSV/PDF), Impressão, Inputs Inline e Operações em Lote (Adianti 8.7+)

> [!NOTE]
> Referência complementar da skill [adianti-datagrid](../SKILL.md) atualizada para o **Adianti Framework 8.7+**, baseada nas seções **4.6.16–4.6.18**, **5.5.1–5.5.3** do livro e nas APIs de `TDataGrid` e `TDataGridColumn` v8.7.

---

## 1. Exportação da DataGrid para CSV e PDF (`4.6.16`)

> [!IMPORTANT]
> Este recurso exporta **os dados atualmente visíveis** na datagrid (já processados pelos `setTransformer`). Para grandes volumes paginados, gere um relatório tabular (`TTableWriterCSV`/`TTableWriterPDF`) consultando o repositório sem `limit`.

### Botões no cabeçalho do `TPanelGroup`
Passe `'register_state' => 'false'` na `TAction` para não alterar a URL do navegador:

```php
$panel->addHeaderActionLink('Exportar PDF', new TAction([$this, 'exportAsPDF'], ['register_state' => 'false']), 'far:file-pdf red');
$panel->addHeaderActionLink('Exportar CSV', new TAction([$this, 'exportAsCSV'], ['register_state' => 'false']), 'fas:table blue');
```

### Exportar CSV (`getOutputData()`)
```php
public function exportAsCSV($param)
{
    try {
        $data = $this->datagrid->getOutputData();
        if ($data) {
            $file = 'app/output/datagrid-export.csv';
            $handler = fopen($file, 'w');
            foreach ($data as $row) {
                fputcsv($handler, $row, ';');
            }
            fclose($handler);
            parent::openFile($file);
        }
    } catch (Exception $e) {
        new TMessage('error', $e->getMessage());
    }
}
```

### Exportar PDF (`Dompdf` + `TWindow` + `prepareForPrinting()` no 8.7+)
No Adianti 8.7+, marque colunas que não devem sair no PDF com `$column->disablePrinting()` e chame `$html->prepareForPrinting()` antes de `$html->getContents()` (remove botões de ação e colunas não imprimíveis automaticamente):

```php
public function exportAsPDF($param)
{
    try {
        $html = clone $this->datagrid;
        $html->prepareForPrinting(); // Adianti 8.7+: omite ações e colunas com disablePrinting()
        $contents = file_get_contents('app/resources/styles-print.html') . $html->getContents();

        $dompdf = new \Dompdf\Dompdf();
        $dompdf->loadHtml($contents);
        $dompdf->setPaper('A4', 'portrait');
        $dompdf->render();

        $file = 'app/output/datagrid-export.pdf';
        file_put_contents($file, $dompdf->output());

        $window = TWindow::create('Exportação PDF', 0.8, 0.8);
        $object = new TElement('object');
        $object->data  = $file;
        $object->type  = 'application/pdf';
        $object->style = 'width: 100%; height: calc(100% - 10px)';
        $window->add($object);
        $window->show();
    } catch (Exception $e) {
        new TMessage('error', $e->getMessage());
    }
}
```

---

## 2. Inputs Inline e `TCheckButton` em Formulário (`4.6.17`, `4.6.18`)

Para postar campos (`TEntry`, `TCheckButton`) inseridos dentro das linhas da grid:
1. Envolva o `TPanelGroup` da grid dentro de um `TForm`.
2. Desligue o clique padrão da linha: `$this->datagrid->disableDefaultClick();`.
3. No `onReload()`, atribua o widget à propriedade do item **e registre-o no formulário com `$this->form->addField($widget)`** — sem `addField()`, o valor não é enviado no POST.

```php
// No onReload()
$item->check = new TCheckButton('check_' . $object->id);
$item->check->setIndexValue('on');

$item->address = new TEntry('address_' . $object->id);
$item->address->setValue($object->address);
$item->address->setSize('100%');

$this->datagrid->addItem($item);
$this->form->addField($item->check);   // Obrigatório!
$this->form->addField($item->address); // Obrigatório!
```

No método `onSave($param)`, percorra `$this->form->getFields()` para ler dinamicamente os campos gerados por ID.

---

## 3. Edição Inline Nativa (`setEditAction` 8.7+) e Edição Instantânea em Lote (`5.5.1`)

### Opção A: Edição Inline Nativa por Coluna (Adianti 8.7+)
Permite editar diretamente a célula com clique, sem construir `TEntry` manualmente em `setTransformer()`:

```php
$edit_action = new TDataGridAction([$this, 'onInlineEdit']);
$edit_action->setField('id');
$column_description->setEditAction($edit_action);

public static function onInlineEdit($param)
{
    try {
        TTransaction::open(self::$database);
        $object = Product::find($param['key']);
        if ($object) {
            $object->{$param['field']} = $param['value'];
            $object->store();
        }
        TTransaction::close();
        TToast::show('success', 'Atualizado', 'bottom center', 'far:check-circle');
    } catch (Exception $e) {
        TTransaction::rollback();
        TToast::show('error', $e->getMessage(), 'bottom center', 'fas:exclamation-triangle');
    }
}
```

> [!TIP]
> **Mestre-Detalhe dinâmico (8.7+):** use `$this->datagrid->setMutationAction(new TAction([$this, 'onGridMutate']))` para disparar um callback automático sempre que linhas forem inseridas ou removidas dinamicamente da grid.

### Opção B: Edição Instantânea em Lote com `TEntry` + `setExitAction` (`5.5.1`)

Atualiza o banco assim que o usuário sai do campo (`TAB` ou clique fora), sem perder busca nem paginação:

```php
// No __construct(): transformer retorna um TEntry com setExitAction
$column_price->setTransformer(function ($value, $object, $row) {
    $widget = new TEntry('sale_price_' . $object->id);
    $widget->setValue($object->sale_price);
    $widget->setNumericMask(2, ',', '.', true);
    $widget->setSize(120);
    $widget->setFormName('form_search_Product'); // Nome do form da página

    $action = new TAction([$this, 'onSaveInline'], [
        'column' => 'sale_price',
        'product_description' => $object->description
    ]);
    $widget->setExitAction($action);
    return $widget;
});

// Método estático disparado na saída do campo
public static function onSaveInline($param)
{
    $name   = $param['_field_name'];
    $value  = $param['_field_value'];
    $column = $param['column'];

    $parts = explode('_', $name);
    $id    = end($parts);

    try {
        TTransaction::open(self::$database);
        $object = Product::find($id);
        if ($object) {
            $object->$column = $value;
            $object->store();
        }
        TTransaction::close();
        TToast::show('success', "<b>{$param['product_description']}</b> atualizado", 'bottom center', 'far:check-circle');
    } catch (Exception $e) {
        TTransaction::rollback();
        TToast::show('error', $e->getMessage(), 'bottom center', 'fas:exclamation-triangle');
    }
}
```

---

## 4. Seleção e Exclusão em Lote entre Páginas (`5.5.2`, `5.5.3`)

Armazenar os selecionados em `TSession` permite navegar entre páginas e alterar filtros **sem perder a seleção**.

### 4.1 Configuração no `__construct()`
```php
$column_id->setTransformer([$this, 'formatRow']);

$action_select = new TDataGridAction([$this, 'onSelect'], [
    'id' => '{id}',
    'register_state' => 'false'
]);
$action_select->setButtonClass('btn btn-default');
$this->datagrid->addAction($action_select, 'Selecionar', 'far:square fa-fw black');

// Botão de ação em lote no cabeçalho do painel
$panel->addHeaderActionLink('Excluir selecionados', new TAction([$this, 'deleteSelected']), 'fas:trash red');
```

### 4.2 Marcar/Desmarcar (`onSelect`) + Destaque Visual (`formatRow`)
```php
public function onSelect($param)
{
    $selected = TSession::getValue(__CLASS__ . '_selected_objects') ?? [];
    $id = $param['id'];

    if (isset($selected[$id])) {
        unset($selected[$id]);
    } else {
        // Para exclusão em lote basta armazenar $id; para relatórios/seleção armazene $object->toArray()
        $selected[$id] = $id;
    }

    TSession::setValue(__CLASS__ . '_selected_objects', $selected);
    $this->onReload(func_get_arg(0));
}

public function formatRow($value, $object, $row)
{
    $selected = TSession::getValue(__CLASS__ . '_selected_objects');
    if ($selected && in_array((int) $value, array_keys($selected))) {
        $row->style = 'background: #abdef9';
        $icon = $row->find('i', ['class' => 'far fa-square fa-fw black'])[0] ?? null;
        if ($icon) {
            $icon->class = 'far fa-check-square fa-fw black';
        }
    }
    return $value;
}
```

### 4.3 Processamento Final (`deleteSelected`)
```php
public function deleteSelected()
{
    $selected = TSession::getValue(__CLASS__ . '_selected_objects');
    if ($selected) {
        try {
            TTransaction::open(self::$database);
            foreach ($selected as $id) {
                $object = self::$activeRecord::find($id);
                if ($object) {
                    $object->delete();
                }
            }
            TTransaction::close();
            new TMessage('info', 'Registros excluídos com sucesso.');
        } catch (Exception $e) {
            TTransaction::rollback();
            new TMessage('error', $e->getMessage());
        }
    }
    TSession::setValue(__CLASS__ . '_selected_objects', []);
    $this->onReload();
}
```
