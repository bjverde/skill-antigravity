---
name: adianti-codegen
description: >
  Cria telas List.php e Form.php para o Adianti Framework seguindo os padrões do projeto.
  Use quando o usuário pedir para criar telas, views, ou arquivos de consulta/cadastro para uma Model.
  TRIGGER: criar tela, List.php, Form.php, view, consulta, cadastro, Adianti, gerador de tela.
---

# Skill: Gerador de Telas Adianti Framework (List & Form)

> [!NOTE]
> Esta skill fornece diretrizes e templates para a criação de telas de consulta (`List.php`) e cadastro (`Form.php`) utilizando o Adianti Framework, integrando os padrões de campos, colunas, filtros de data e permissões do projeto.

## 📐 Padrões Gerais

| Elemento | Padrão Obrigatório | Referência |
| :--- | :--- | :--- |
| **Herança** | Todas as classes de visualização estendem `TPage` | — |
| **Banco de Dados** | Usar sempre `Constantes::DATABASE_MAIN` | — |
| **Componentes de UI** | `BootstrapFormBuilder` (Form) e `BootstrapDatagridWrapper` (List) | — |
| **Texto / FK / Datas** | `TEntry`, `TDBCombo`, `TDate` ou `TDateTime` (filtros de data De/Até em `List.php`) | [adianti-datagrid](../adianti-datagrid/SKILL.md) |
| **Estilo de Código dos Campos** | Agrupar configurações junto à instância do campo (Padrão FormDin default vs Adianti sob demanda) | [adianti-form-field-style](../adianti-form-field-style/SKILL.md) |
| **Formulários e Componentes** | `BootstrapFormBuilder`, máscaras, validações, `TDB*`, uploads e ciclo CRUD (`onSave`/`onEdit`) | [adianti-form](../adianti-form/SKILL.md) |
| **Colunas e DataGrid** | Ordenação obrigatória (`onReload`), datas BR, paginação, transformers e ações | [adianti-datagrid](../adianti-datagrid/SKILL.md) |
| **Validação `NOT NULL`** | Aplicar `$field->addValidation("Label", new TRequiredValidator());` junto da criação do campo | — |
| **Metadados de Registro** | Incluir `include_info_registro_*.php` (`form`, `grid`, `search`) para rastreabilidade | — |

> [!IMPORTANT]
> Sempre confira o schema/Model antes de gerar a tela: todo campo `NOT NULL` precisa de `TRequiredValidator`, toda coluna de data em listagem precisa do filtro De/Até e toda tela gerada exige registro de permissão (`adianti-permission`).

---

## Template: `<Nome>List.php`

### Estrutura da Classe
```php
class <Nome>List extends TPage
{
    private $form;
    private $datagrid;
    private $pageNavigation;
    private $loaded;
    private $filter_criteria;
    private static $database = Constantes::DATABASE_MAIN;
    private static $activeRecord = '<ModelName>';
    private static $primaryKey = '<pk_field>';
    private static $formName = 'form_<Nome>List';
    private $showMethods = ['onReload', 'onSearch', 'onRefresh', 'onClearFilters', 'onGlobalSearch'];
    private $limit = 20;

    public function __construct($param = null)
    {
        parent::__construct();
        // Configurar adianti_target_container se presente em $param

        $this->form = new BootstrapFormBuilder(self::$formName);
        $this->form->setFormTitle("Listagem de <Nome>");

        // Adicionar campos de filtro (TEntry, TDBCombo, etc.)
        // Exemplo: $id = new TEntry('id');

        // Renderização de Campos
        // $this->form->addFields([new TLabel("ID:")], [$id]);

        // IMPORTANTE: Incluir busca de metadados
        require_once 'include_info_registro_form.php';

        $this->form->setData(TSession::getValue(__CLASS__.'_filter_data'));

        // Ações do Formulário
        $this->form->addAction("Buscar", new TAction([$this, 'onSearch']), 'fas:search #ffffff')->addStyleClass('btn-primary');
        $this->form->addAction("Cadastrar", new TAction(['<Nome>Form', 'onEdit']), 'fas:plus #69aa46');
        $this->form->addAction("Limpar", new TAction([$this, 'onClear']), Constantes::BTN_CLEAR);

        // creates a Datagrid
        $this->datagrid = new TDataGrid;
        $this->datagrid->setId(__CLASS__.'_datagrid');

        $this->filter_criteria = new TCriteria;
        $this->datagrid = new BootstrapDatagridWrapper($this->datagrid);
        $this->datagrid->datatable = 'true';
        $this->datagrid->style = 'width: 100%';
        $this->datagrid->disableDefaultClick();
        $this->datagrid->setHeight(Constantes::GRID_HEIGHT);

        // Colunas (Seguir padrões da skill adianti-datagrid)
        // Exemplo: $column = new TDataGridColumn('field', 'Label', 'left');
        // $this->datagrid->addColumn($column);

        require_once 'include_info_registro_grid.php';

        // Ações da Grid
        $action_edit = new TDataGridAction(['<Nome>Form', 'onEdit'], ['key' => '{' . self::$primaryKey . '}']);
        $action_edit->setImage('far:edit #478fca');
        $this->datagrid->addAction($action_edit);

        $action_del = new TDataGridAction([$this, 'onDelete'], ['key' => '{' . self::$primaryKey . '}']);
        $action_del->setImage('fas:trash-alt #dd5a43');
        $this->datagrid->addAction($action_del);

        $this->datagrid->createModel();

        // Navegação e Painel
        $this->pageNavigation = new TPageNavigation;
        $this->pageNavigation->setAction(new TAction([$this, 'onReload']));

        $panel = new TPanelGroup();
        $panel->add($this->datagrid);
        $panel->addFooter($this->pageNavigation);

        // Layout (TVBox / TBreadCrumb)
        $container = new TVBox;
        $container->style = 'width: 100%';
        $container->add($this->form);
        $container->add($panel);
        parent::add($container);
    }

    public function onClear($param){
        TFormDinGridColumn::clearListFilter($this, __CLASS__);
    }    

    // Métodos obrigatórios: onSearch, onReload, onDelete, onShow, show, manageRow
    // Implementar lógica de filtros em onSearch mapeando os campos do form.
    // Incluir 'include_info_registro_search.php' dentro de onSearch.
}
```

---

## Template: `<Nome>Form.php`

### Estrutura da Classe
```php
class <Nome>Form extends TPage
{
    protected BootstrapFormBuilder $form;
    private static $database = Constantes::DATABASE_MAIN;
    private static $activeRecord = '<ModelName>';
    private static $primaryKey = '<pk_field>';
    private static $formName = 'form_<Nome>Form';

    public function __construct($param = null)
    {
        parent::__construct();
        $this->form = new BootstrapFormBuilder(self::$formName);
        $this->form->setFormTitle("Cadastro de <Nome>");

        $pk = new TEntry(self::$primaryKey);
        $pk->setEditable(false);

        // --- DEFINIÇÃO E CONFIGURAÇÃO DOS CAMPOS (Estilo: adianti-form-field-style | Componentes: adianti-form) ---
        // Exemplo:
        // $nome = new TEntry('nome');
        // $nome->addValidation("Nome", new TRequiredValidator()); // Se for NOT NULL no banco
        // $nome->setSize('100%');
        // 
        // $fk_id = new TDBCombo('fk_id', self::$database, 'TargetModel', 'id', '{name}');
        // $fk_id->setSize('100%');
        // 
        // $data = new TDate('data');
        // $data->setMask('dd/mm/yyyy');
        // $data->setDatabaseMask('yyyy-mm-dd');
        // $data->setSize('100%');

        // --- ADICIONAR AO FORM ---
        // $this->form->addFields([new TLabel("ID:")], [$pk]);

        // Ações
        $this->form->addAction("Salvar", new TAction([$this, 'onSave']), 'fas:save #ffffff')->addStyleClass('btn-primary');
        $this->form->addAction("Limpar", new TAction([$this, 'onClear']), 'fas:eraser #dd5a43');
        $this->form->addAction("Voltar", new TAction(['<Nome>List', 'onShow']), 'fas:arrow-left #000000');

        $container = new TVBox;
        $container->style = 'width: 100%';
        $container->add($this->form);
        parent::add($container);
    }

    public function onSave($param = null)
    {
        try {
            TTransaction::open(self::$database);
            $this->form->validate();
            $data = $this->form->getData();

            $object = new <ModelName>;
            $object->fromArray((array) $data);
            $object->store();

            $data->{self::$primaryKey} = $object->{self::$primaryKey};
            $this->form->setData($data);

            TTransaction::close();
            new TMessage('info', "Registro salvo", new TAction(['<Nome>List', 'onShow']));
        } catch (Exception $e) {
            new TMessage('error', $e->getMessage());
            TTransaction::rollback();
        }
    }

    // Métodos obrigatórios: onEdit, onClear
}
```

---

## Processo de Finalização

Após a geração das telas (List & Form), você **DEVE obrigatoriamente** realizar o registro de permissões no banco de dados e no menu do sistema seguindo as skills [adianti-permission](../adianti-permission/SKILL.md) e [adianti-menuxml](../adianti-menuxml/SKILL.md):

1. Gere os inserts SQL para `system_program` e `system_group_program` (via [adianti-migration](../adianti-migration/SKILL.md)).
2. Adicione a entrada no `menu.xml` (geralmente apenas para a tela `List`).

---

## 🏁 Checklist de Conclusão

- [ ] As classes `<Nome>List` e `<Nome>Form` estendem `TPage` e usam `Constantes::DATABASE_MAIN`?
- [ ] Todos os campos seguem o estilo de [adianti-form-field-style](../adianti-form-field-style/SKILL.md), os componentes/validações de [adianti-form](../adianti-form/SKILL.md) e campos `NOT NULL` têm `TRequiredValidator`?
- [ ] Filtros de data De/Até, colunas, paginação e ações em `List.php` seguem [adianti-datagrid](../adianti-datagrid/SKILL.md)?
- [ ] Os includes `include_info_registro_form.php`, `include_info_registro_grid.php` e `include_info_registro_search.php` foram adicionados?
- [ ] Foram gerados os registros de permissão (`adianti-permission`) e a entrada no menu (`adianti-menuxml`)?
