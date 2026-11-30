---
name: adianti-datagrid
description: >
  Guia completo de DataGrids e telas de listagem (List.php) atualizado para o Adianti Framework 8.7+:
  BootstrapDatagridWrapper, colunas ordenáveis, formatação brasileira de datas (TFormDinGridTransformer),
  filtros de intervalo de data (De/Até), ações de linha/condicionais/POST, TDataGridActionGroup,
  paginação com contadores (TPageNavigation::enableCounters), agrupamento/subtotais (addGroup),
  totais declarativos (enableTotal), edição inline nativa (setEditAction), busca por coluna,
  AdiantiStandardListTrait, transformers, exportação CSV/PDF e operações em lote.
  TRIGGER: datagrid, TDataGrid, BootstrapDatagridWrapper, TDataGridColumn, TDataGridAction,
  TDataGridActionGroup, TPageNavigation, enableCounters, AdiantiStandardListTrait,
  AdiantiStandardFormListTrait, List.php, coluna, ordenação, onReload, onSearch, onDelete,
  setTransformer, setTotalFunction, enableTotal, addGroup, setGroupColumn, setEditAction,
  setActionSide, enablePost, disableHtmlConversion, prepareForPrinting, setMutationAction,
  setDisplayCondition, TFormDinGridTransformer, daterange, filtro de data, De/Até, exportAsCSV,
  exportAsPDF, edição em lote, exclusão em lote, seleção em lote, enablePopover, enableAutoHide,
  datatable, enableSearch.
---

# Skill: DataGrids e Telas de Listagem (Adianti Framework 8.7+)

> [!NOTE]
> Esta skill está **atualizada e pensada para o Adianti Framework 8.7 em diante**, consolidando os padrões do projeto, os capítulos **4.6**, **5.1–5.5** e **6.8.6** do livro e as APIs reais de `system/lib/adianti/widget/datagrid` (`TDataGrid`, `TDataGridColumn`, `TDataGridAction`, `TDataGridActionGroup`, `TPageNavigation`).

## 📚 Mapa de Referências (Progressive Disclosure)

Consulte os guias complementares sob demanda conforme a necessidade da tela:

| Assunto | Quando consultar | Arquivo |
| :--- | :--- | :--- |
| **Transformers, Cálculos, Agrupamento & UX (8.7+)** | Moeda, badges, links, imagens, `TProgressBar`, `enableTotal`, `setTotalFunction`, `addGroup`/`setGroupColumn`, Popover condicional, scroll, `enableAutoHide`, DataTables, `enableSearch` (grid e coluna), `disableHtmlConversion` | [columns_transformers_calculations.md](references/columns_transformers_calculations.md) |
| **Exportação, Impressão & Operações em Lote (8.7+)** | Exportar CSV/PDF, `prepareForPrinting`/`disablePrinting`, edição inline nativa (`setEditAction`), inputs inline (`TEntry`), `TCheckButton`, `setMutationAction`, edição instantânea (`5.5.1`), exclusão em lote (`5.5.2`) e seleção entre páginas (`5.5.3`) | [actions_export_batch.md](references/actions_export_batch.md) |
| **DataGrid em Mestre-Detalhe (Subitens)** | Grade temporária com `generateHiddenFields()`, edição e exclusão de linhas com `replaceRowById()` e `removeRowById()` para formulários de pedidos/vendas | [adianti-master-detail](../adianti-master-detail/SKILL.md) |

---

## 1. Estrutura Base & Responsividade (`4.6.2`, `6.8.6`)

Use sempre `BootstrapDatagridWrapper` envolvendo `TDataGrid`, largura em percentual (`100%`) e `TPanelGroup` com `overflow-x:auto` para responsividade em telas menores.

```php
$this->datagrid = new BootstrapDatagridWrapper(new TDataGrid);
$this->datagrid->style = 'width: 100%';
$this->datagrid->disableDefaultClick(); // Evita disparar a 1ª ação ao clicar na linha

// ... adição de colunas e ações ...

$this->datagrid->createModel(); // Obrigatório antes de exibir ou popular

$panel = new TPanelGroup;
$panel->add($this->datagrid)->style = 'overflow-x:auto';
$panel->addFooter($this->pageNavigation);
```

| Recurso Responsivo | Como aplicar | Quando usar |
| :--- | :--- | :--- |
| **Scroll Horizontal** | `$panel->add($this->datagrid)->style = 'overflow-x:auto';` | Padrão em toda listagem |
| **Scroll Vertical (cabeçalho fixo)** | `$this->datagrid->makeScrollable(); $this->datagrid->setHeight(300);` | Grids sem paginação ou altura fixa (`Constantes::GRID_HEIGHT`) |
| **Colunas Auto-Escondidas** | `$column->enableAutoHide(600);` *(múltiplos de 100px)* | Ocultar colunas secundárias em telas menores |
| **DataTables** | `$this->datagrid->datatable = 'true';` | Expansão responsiva com botão `(+)` na linha |

---

## 2. Padrões Obrigatórios de Colunas (`TDataGridColumn`)

| Tipo de Coluna | Alinhamento | Largura / Transformador | Ordenação |
| :--- | :---: | :--- | :---: |
| **IDs e Códigos** | `center` | `70px` ou `100px` (ou `10%`) | Obrigatória (`onReload`) |
| **Textos e Nomes** | `left` | — | Obrigatória (`onReload`) |
| **Valores Monetários / Números** | `right` | Formatador numérico/monetário | Obrigatória (`onReload`) |
| **Apenas Data (`DATE`)** | `left` | `TFormDinGridTransformer::gridDate($value, $object, $row)` | Obrigatória (`onReload`) |
| **Data e Hora (`DATETIME`)** | `left` | `TFormDinGridTransformer::gridDateTime($value, $object, $row)` | Obrigatória (`onReload`) |

> [!IMPORTANT]
> **Regras inegociáveis do projeto:**
> 1. **Todas** as colunas visíveis devem ser ordenáveis via `TAction([$this, 'onReload'])` com `setParameter('order', '<field>')` (exceto colunas virtuais/calculadas sem correspondência direta no banco).
> 2. **Todas** as colunas de data e data/hora (`dt_include`, `created_at`, `updated_at`, `data_*`) devem usar `TFormDinGridTransformer::gridDate()` ou `TFormDinGridTransformer::gridDateTime()`.

```php
// Coluna ID (Ordenável)
$column_id = new TDataGridColumn('id', 'ID', 'center', '70px');
$order_id = new TAction([$this, 'onReload']);
$order_id->setParameter('order', 'id');
$column_id->setAction($order_id);

// Coluna Relacionamento (FK via propriedade mágica do TRecord)
$column_state = new TDataGridColumn('state->name', 'Estado', 'left');
$order_state = new TAction([$this, 'onReload']);
$order_state->setParameter('order', 'state_id');
$column_state->setAction($order_state);

// Coluna Data/Hora (Ordenável + Formatação BR)
$column_created_at = new TDataGridColumn('created_at', 'Criado em', 'left');
$column_created_at->setTransformer(function ($value, $object, $row) {
    return TFormDinGridTransformer::gridDateTime($value, $object, $row);
});
$order_created_at = new TAction([$this, 'onReload']);
$order_created_at->setParameter('order', 'created_at');
$column_created_at->setAction($order_created_at);

$this->datagrid->addColumn($column_id);
$this->datagrid->addColumn($column_state);
$this->datagrid->addColumn($column_created_at);
```

---

## 3. Ações de Linha (`4.6.1`–`4.6.4`)

Mapeie atributos da linha com chaves `{atributo}` no 2º parâmetro de `TDataGridAction`.

```php
// Ações padrão (até 3 ações: direto na grid)
$action_edit = new TDataGridAction(['PessoaForm', 'onEdit'], ['key' => '{id}']);
$action_del  = new TDataGridAction([$this, 'onDelete'], ['key' => '{id}']);
// $action_del->enablePost(); // Adianti 8.7+: envia via POST em vez de GET (ações sensíveis)

// Opcional: exibir como botão Bootstrap ou mover coluna de ações para a direita (8.7+)
// $action_edit->setUseButton(true);
// $this->datagrid->setActionSide('right'); // 'left' (default) ou 'right'
// $this->datagrid->setActionWidth('60px');

// Opcional: exibição condicional por registro (retorna bool)
$action_del->setDisplayCondition(function ($object) {
    return $object->status !== 'FINALIZADO';
});

$this->datagrid->addAction($action_edit, 'Editar', 'far:edit #478fca');
$this->datagrid->addAction($action_del, 'Excluir', 'fas:trash-alt #dd5a43');
```

> [!TIP]
> **Mais de 3 ações por linha?** Use `TDataGridActionGroup` para agrupar em um menu dropdown e evitar poluição visual:
> ```php
> $action_group = new TDataGridActionGroup('Ações', 'fa:th');
> $action_group->addHeader('Opções');
> $action_group->addAction($action_edit);
> $action_group->addSeparator();
> $action_group->addAction($action_del);
> $this->datagrid->addActionGroup($action_group);
> ```

---

## 4. Ciclo de Listagem, Paginação e Exclusão (`5.1.2`, `5.1.3`, `5.2.2`)

### Escolha da Abordagem

| Abordagem | Quando usar | Requisitos |
| :--- | :--- | :--- |
| **`AdiantiStandardListTrait`** (`5.1.2`) | Listagens CRUD padrão com filtros simples (`addFilterField`) | Propriedades `protected $form`, `$datagrid`, `$pageNavigation`; configurar `setDatabase`, `setActiveRecord`, `setDefaultOrder` |
| **`AdiantiStandardFormListTrait`** (`5.1.3`) | Cadastros pequenos (até ~30 registros) com Form + Grid na mesma tela | `setLimit(-1)` para desligar paginação |
| **Controle Manual (`onSearch` + `onReload`)** (`5.2.2`) | Padrão do projeto (`adianti-codegen`), filtros complexos (De/Até, múltiplos `TCriteria`, `include_info_registro_*.php`) | Implementar `onSearch`, `onReload`, `onDelete`, `Delete`, `show` |

### Padrão Manual Completo (`onReload`, `onSearch`, `onDelete`, `show`)

```php
public function onSearch($param = null)
{
    $data = $this->form->getData();
    $filters = [];

    if (!empty($data->nome)) {
        $filters[] = new TFilter('nome', 'like', "%{$data->nome}%");
    }

    TSession::setValue(__CLASS__ . '_filters', $filters);
    TSession::setValue(__CLASS__ . '_filter_data', $data);
    $this->form->setData($data);

    // Sempre voltar para a 1ª página ao filtrar
    $param = ['offset' => 0, 'first_page' => 1];
    $this->onReload($param);
}

public function onReload($param = null)
{
    try {
        TTransaction::open(self::$database);

        $repository = new TRepository(self::$activeRecord);
        $limit = $this->limit ?? 20;

        $criteria = new TCriteria;
        if (empty($param['order'])) {
            $param['order'] = self::$primaryKey;
            $param['direction'] = 'desc';
        }
        $criteria->setProperties($param); // order, direction, offset
        $criteria->setProperty('limit', $limit);

        if ($filters = TSession::getValue(__CLASS__ . '_filters')) {
            foreach ($filters as $filter) {
                $criteria->add($filter);
            }
        }

        $objects = $repository->load($criteria, false);
        $this->datagrid->clear();
        if ($objects) {
            foreach ($objects as $object) {
                $this->datagrid->addItem($object);
            }
        }

        // CRÍTICO: resetProperties() antes do count() para remover limit/offset/order
        $criteria->resetProperties();
        $count = $repository->count($criteria);

        $this->pageNavigation->setCount($count);
        $this->pageNavigation->setProperties($param);
        $this->pageNavigation->setLimit($limit);
        // Dica Adianti 8.7+: chame $this->pageNavigation->enableCounters(); no __construct() para exibir "X a Y de Z registros"

        TTransaction::close();
        $this->loaded = true;
    } catch (Exception $e) {
        new TMessage('error', $e->getMessage());
        TTransaction::rollback();
    }
}

public static function onDelete($param)
{
    $action = new TAction([__CLASS__, 'Delete']);
    $action->setParameters($param);
    new TQuestion('Deseja realmente excluir este registro?', $action);
}

public static function Delete($param)
{
    try {
        $key = $param['key'];
        TTransaction::open(self::$database);
        $object = new Pessoa($key, false);
        $object->delete();
        TTransaction::close();

        $pos_action = new TAction([__CLASS__, 'onReload']);
        new TMessage('info', 'Registro excluído com sucesso.', $pos_action);
    } catch (Exception $e) {
        new TMessage('error', $e->getMessage());
        TTransaction::rollback();
    }
}

public function show()
{
    if (!$this->loaded && (!isset($_GET['method']) || !in_array($_GET['method'], ['onReload', 'onSearch']))) {
        $this->onReload(func_get_arg(0));
    }
    parent::show();
}
```

> [!CAUTION]
> **Dois erros clássicos em `onReload` / `show`:**
> 1. Esquecer `$criteria->resetProperties()` antes de `$repository->count($criteria)` — o `TPageNavigation` fica com contagem errada por herdar `limit` e `offset`.
> 2. Sobrescrever `show()` sem chamar `parent::show()` ou sem verificar `$this->loaded` — causa página em branco ou consulta duplicada no banco.

---

## 5. Filtros de Intervalo de Datas (`De` / `Até`)

Para todo campo de data/hora usado como filtro em telas `List.php`, crie um par de campos `TDate` com sufixos `_de` e `_ate` garantindo cobertura completa do dia (`00:00:00` a `23:59:59`).

| Regra | Padrão |
| :--- | :--- |
| **Componente** | `TDate` (mesmo quando a coluna no banco é `DATETIME`) |
| **Nomenclatura** | `<campo>_de` (início) e `<campo>_ate` (fim) |
| **Máscaras** | `setMask('dd/mm/yyyy')` e `setDatabaseMask('yyyy-mm-dd')` |
| **Filtro `DATETIME`** | `>=` com `' 00:00:00'` e `<=` com `' 23:59:59'` |
| **Filtro `DATE`** | `>=` e `<=` sem sufixo de hora |

```php
// 1. Declaração no __construct (seguir estilo de adianti-form-field-style)
$dt_include_de = new TDate('dt_include_de');
$dt_include_de->setMask('dd/mm/yyyy');
$dt_include_de->setDatabaseMask('yyyy-mm-dd');
$dt_include_de->setSize('100%');

$dt_include_ate = new TDate('dt_include_ate');
$dt_include_ate->setMask('dd/mm/yyyy');
$dt_include_ate->setDatabaseMask('yyyy-mm-dd');
$dt_include_ate->setSize('100%');

$this->form->addFields(
    [new TLabel('Inclusão De:')], [$dt_include_de],
    [new TLabel('Inclusão Até:')], [$dt_include_ate]
);

// 2. Aplicação no onSearch()
if (!empty($data->dt_include_de)) {
    $filters[] = new TFilter('dt_include', '>=', $data->dt_include_de . ' 00:00:00');
}
if (!empty($data->dt_include_ate)) {
    $filters[] = new TFilter('dt_include', '<=', $data->dt_include_ate . ' 23:59:59');
}
```

---

## 🏁 Checklist de Conclusão

- [ ] A grid usa `BootstrapDatagridWrapper(new TDataGrid)` com `width: 100%`, `createModel()` e `TPanelGroup` com `overflow-x:auto`?
- [ ] Todas as colunas visíveis possuem `TAction([$this, 'onReload'])` com parâmetro `order`?
- [ ] Colunas de data/hora usam `TFormDinGridTransformer::gridDate()` / `gridDateTime()` e respeitam o alinhamento (`center` IDs, `left` textos/datas, `right` valores)?
- [ ] Filtros de período usam `_de` / `_ate` com `TDate`, `setDatabaseMask('yyyy-mm-dd')` e `00:00:00` / `23:59:59` para `DATETIME`?
- [ ] No `onReload()`, `$criteria->resetProperties()` é chamado antes de `$repository->count($criteria)` e no `onSearch()` `offset = 0` / `first_page = 1`?
- [ ] A exclusão usa confirmação em dois passos (`TQuestion` em `onDelete` → `Delete` com `TTransaction` e `pos_action` para `onReload`)?
- [ ] Se houver mais de 3 ações por linha, usou `TDataGridActionGroup`?
