# Recursos Avançados de `TRecord` e Relacionamentos

Referência detalhada sobre encapsulamento, Soft Deletes, verificação nativa de dependências, Readers/Writers, conversões, renderização/cálculos e relacionamentos (Composição, Agregação e Atalhos) no Adianti Framework 8.

---

## 1. Encapsulamento e Validação de Atributos (`set_<campo>`)

No Adianti, qualquer método `set_<atributo>($value)` intercepta a atribuição direta `$obj->atributo = $valor`. Para persistir o valor validado no Active Record, grave-o no array interno `$this->data['atributo']`.

```php
class Customer extends TRecord
{
    public function set_birthdate($value)
    {
        $parts = explode('-', $value);
        if (count($parts) === 3 && checkdate((int) $parts[1], (int) $parts[2], (int) $parts[0]))
        {
            $this->data['birthdate'] = $value;
        }
        else
        {
            throw new Exception("Não pode atribuir '{$value}' em birthdate");
        }
    }
}
```

### Getters Virtuais (Atributos Derivados)

Qualquer método `get_<nome>()` pode simular um atributo virtual (ex: `$customer->city_name`), aproveitando o cache em memória do objeto relacionado:

```php
public function get_city_name()
{
    return $this->get_city()->name;
}
```

---

## 2. Readers e Writers no `addAttribute()`

`parent::addAttribute($attribute, $writer = NULL, $reader = NULL)` permite interceptar o transporte de um campo entre a aplicação e o banco:
- **2º parâmetro (`$writer`)**: executado antes de gravar no banco (`store`).
- **3º parâmetro (`$reader`)**: executado ao ler do banco (`load`).

Aceita closures `function($value, $object)`, `'Classe::metodo'` ou `['Classe', 'metodo']`.

```php
public function __construct($id = NULL, $callObjectLoad = TRUE)
{
    parent::__construct($id, $callObjectLoad);

    parent::addAttribute(
        'segredo',
        function ($value, $object) {
            return CryptoService::encrypt($value); // WRITE_CALLBACK
        },
        function ($value, $object) {
            return CryptoService::decrypt($value); // READ_CALLBACK
        }
    );
}
```

---

## 3. Soft Deletes, Auditoria de Usuário/Unidade e `PREFILTERS`

### Soft Delete (`DELETEDAT`, `DELETEDBY`, `withTrashed`, `restore`)

Definir `const DELETEDAT = 'deleted_at';` faz com que:
1. `delete()` execute um `UPDATE` preenchendo `deleted_at` (e `deleted_by` se `const DELETEDBY` estiver definida, usando `USERBYATT`) em vez de `DELETE` físico.
2. Consultas padrão (`find`, `load`, `where`, `first`, `last`) ignorem automaticamente registros com `deleted_at` preenchido.

Para **incluir ou restaurar registros excluídos logicamente**:

```php
// Via Fluent API (inclui excluídos)
$todos = Customer::withTrashed()
                 ->where('status', '=', 'A')
                 ->load();

// Primeiro e último incluindo excluídos ($withTrashed = TRUE)
$primeiro = Customer::first(true);
$ultimo   = Customer::last(true);

// Restaurar registro excluído logicamente (limpa DELETEDAT)
$registro = Customer::withTrashed()->where('id', '=', 10)->first();
if ($registro) {
    $registro->restore();
}
```

### Auditoria de Usuário e Unidade (Projeto Template)

> [!NOTE]
> `CREATEDBY`, `UPDATEDBY`, `DELETEDBY`, `USERBYATT` e `CREATEDIN` utilizam variáveis de sessão preenchidas pelo **Adianti Template** (`userid`, `login`, `usercustomcode` e `userunitid`).

```php
class Pedido extends TRecord
{
    const TABLENAME  = 'pedido';
    const PRIMARYKEY = 'id';
    const IDPOLICY   = 'serial'; // {max, serial, uuid, uuid7}

    const CREATEDBY  = 'created_by'; // Auditoria automática de usuário que incluiu o registro
    const CREATEDAT  = 'created_at'; // Auditoria automática de data e hora de inclusão do registro
    const UPDATEDBY  = 'updated_by'; // Auditoria automática de usuário que alterou o registro
    const UPDATEDAT  = 'updated_at'; // Auditoria automática de data e hora de alteração do registro
    const DELETEDBY  = 'deleted_by'; // Auditoria automática de usuário que excluiu o registro (softdelete)
    const DELETEDAT  = 'deleted_at'; // Auditoria automática de data e hora de exclusão do registro (softdelete)

    const CREATEDIN  = 'system_unit_id'; // Grava TSession::getValue('userunitid') no INSERT
    //const USERBYATT  = 'userid';       // 'userid' (padrão) | 'login' | 'usercustomcode'

    // Opcional: filtro automático global por unidade ou usuário da sessão
    const PREFILTERS = [
        'system_unit_id' => '{session.userunitid}',
        // 'created_by'  => '{session.userid}',
    ];
}

// Verificar se o registro pertence ao usuário logado (compara CREATEDBY com USERBYATT na sessão)
if ($pedido->isCreatedBySessionUser()) {
    // usuário atual é o criador do registro
}
```

---

## 4. Verificação Nativa de Dependências (`checkDependencies`)

Em vez de deixar o SGBD lançar um erro técnico de Foreign Key (em inglês) — ou escrever validações repetitivas — o `TRecord` disponibiliza `parent::checkDependencies($class, $foreign_key, $id, $label)` dentro do método `delete($id = NULL)`:

```php
class City extends TRecord
{
    public function delete($id = NULL)
    {
        $id = isset($id) ? $id : $this->id;

        // Se houver vínculos, lança Exception amigável:
        // Encontrados (13) registros em "Cliente". O registro não pode ser excluído.
        parent::checkDependencies('Customer', 'city_id', $id, 'Cliente');

        parent::delete($id);
    }
}
```

> [!TIP]
> Você também pode validar dependências com regras de negócio mais complexas no hook `onBeforeDelete($object)` (consulte a seção 6 do [SKILL.md](../SKILL.md)).

---

## 5. Utilitários de `TRecord`: `create`, `first`, `last`, Array, JSON, `render` e `evaluate`

```php
// Criação + gravação em 1 chamada estática
$novo = Customer::create([
    'name'        => 'Antonio Silva',
    'category_id' => 1,
    'city_id'     => 1,
]);

// Primeiro e último registro pela PRIMARYKEY
$first = Customer::first();
$last  = Customer::last();

// Conversão Active Record <-> Array
$array = $customer->toArray();              // todos os atributos
$parcial = $customer->toArray(['id', 'name']); // apenas atributos filtrados

$customer2 = new Customer;
$customer2->fromArray([
    'name'        => 'Cliente via array',
    'category_id' => 1,
    'city_id'     => 1,
]);
$customer2->store();

// Conversão para JSON
$json = $customer->toJson();

// Renderização de template com atributos entre {chaves}
echo $product->render('O produto <b>{id}</b> é <u>{description}</u>');

// Avaliação de fórmula matemática iniciada por "="
$valorEstoque = $product->evaluate('= {sale_price} * {stock}');
```

---

## 6. Relacionamento de Composição (1:N — Todo/Parte Exclusiva)

Na composição, cada parte (ex: `Contact`) pertence exclusivamente a um todo (ex: `Customer`) via FK na tabela filha.

### Abordagem A: Lazy Loading (Recomendada na maioria dos casos)

Mantém `load()` e `store()` do pai leves e só consulta/persiste filhos quando explicitamente solicitado:

```php
public function addContact(Contact $contact)
{
    $contact->customer_id = $this->id;
    $contact->store();
}

public function getContacts()
{
    return Contact::where('customer_id', '=', $this->id)->load();
}
```

### Abordagem B: Eager Loading (Usando `loadComposite`, `saveComposite`, `deleteComposite`)

Sobrescreve `load()`, `store()` e `delete()` para gerenciar pai e filhos juntos. Avalie o impacto de performance caso a caso.

```php
class Customer extends TRecord
{
    private $contacts = [];

    public function clearParts()
    {
        $this->contacts = [];
    }

    public function addContact(Contact $contact)
    {
        $this->contacts[] = $contact;
    }

    public function getContacts()
    {
        return $this->contacts;
    }

    public function load($id)
    {
        // ($composite_class, $foreign_key, $id, $order = NULL)
        $this->contacts = parent::loadComposite('Contact', 'customer_id', $id);
        return parent::load($id);
    }

    public function store()
    {
        parent::store();
        // ($composite_class, $foreign_key, $id, $objects, $callObjectLoad = FALSE)
        parent::saveComposite('Contact', 'customer_id', $this->id, $this->contacts);
    }

    public function delete($id = NULL)
    {
        $id = isset($id) ? $id : $this->id;
        // ($composite_class, $foreign_key, $id, $callObjectLoad = FALSE)
        parent::deleteComposite('Contact', 'customer_id', $id);
        parent::delete($id);
    }
}
```

---

## 7. Relacionamento de Agregação (N:N — Tabela Associativa)

Na agregação, a parte (ex: `Skill`) é compartilhada entre vários todos (`Customer`) através de uma tabela associativa (`customer_skill` -> model `CustomerSkill`).

> [!IMPORTANT]
> Na agregação, ao salvar ou excluir o "todo" (`Customer`), removem-se apenas os **vínculos** na tabela associativa (`CustomerSkill`), nunca os registros de `Skill`.

### Abordagem A: Lazy Loading (Sob demanda)

```php
public function addSkill(Skill $skill)
{
    $customer_skill = new CustomerSkill;
    $customer_skill->customer_id = $this->id;
    $customer_skill->skill_id    = $skill->id;
    $customer_skill->store();
}

public function getSkills()
{
    return parent::loadAggregate('Skill', 'CustomerSkill', 'customer_id', 'skill_id', $this->id);
}
```

### Abordagem B: Eager Loading (`loadAggregate`, `saveAggregate`, `deleteComposite`)

```php
class Customer extends TRecord
{
    private $skills = [];

    public function clearParts()
    {
        $this->skills = [];
    }

    public function addSkill(Skill $skill)
    {
        $this->skills[] = $skill;
    }

    public function getSkills()
    {
        return $this->skills;
    }

    public function load($id)
    {
        // ($aggregate_class, $join_class, $fk_parent, $fk_child, $id)
        $this->skills = parent::loadAggregate('Skill', 'CustomerSkill', 'customer_id', 'skill_id', $id);
        return parent::load($id);
    }

    public function store()
    {
        parent::store();
        // ($join_class, $fk_parent, $fk_child, $id, $objects)
        parent::saveAggregate('CustomerSkill', 'customer_id', 'skill_id', $this->id, $this->skills);
    }

    public function delete($id = NULL)
    {
        $id = isset($id) ? $id : $this->id;
        parent::deleteComposite('CustomerSkill', 'customer_id', $id);
        parent::delete($id);
    }
}
```

---

## 8. Atalhos Nativos de Relacionamento (`hasMany`, `filterMany`, `belongsToMany`)

Permitem navegar em relações 1:N e N:N diretamente a partir de qualquer `TRecord`, sem precisar criar métodos manuais na Model.

```php
// 1:N simplificado (assume FK "<classe_minuscula>_id", ex: customer_id)
$contacts = Customer::find(1)->hasMany('Contact');

// 1:N completo: hasMany($composite_class, $foreign_key, $primary_key, $order)
$contacts = Customer::find(1)->hasMany('Contact', 'customer_id', 'id', 'type');

// 1:N filtrado: retorna um TRepository encadeável com where(), orderBy(), load()
$contacts = Customer::find(1)
                    ->filterMany('Contact')
                    ->where('type', '=', 'WhatsApp')
                    ->load();

// 1:N filtrado com chaves explícitas
$contacts = Customer::find(1)
                    ->filterMany('Contact', 'customer_id', 'id', 'type')
                    ->where('type', '=', 'Email')
                    ->load();

// N:N simplificado (assume tabela associativa "<pai>_<filho>", ex: customer_skill)
$skills = Customer::find(1)->belongsToMany('Skill');

// N:N completo: belongsToMany($aggregate_class, $join_class, $fk_parent, $fk_child)
$skills = Customer::find(1)
                  ->belongsToMany('Skill', 'CustomerSkill', 'customer_id', 'skill_id');
```

---

## 9. Autorrelacionamento (Hierarquia / Árvore na Mesma Tabela)

Usado quando uma entidade referencia a si mesma (ex.: `Categoria -> categoria_pai_id`, `PlanoContas -> conta_pai_id`, `Departamento -> departamento_pai_id`). Combina **Associação N:1** (para o pai) e **1:N Lazy** (para os filhos) na própria classe `TRecord`.

> [!CAUTION]
> - **Sempre use Lazy Loading** em autorrelacionamentos — **nunca** sobrescreva `load()` com `loadComposite()` apontando para a própria classe, pois isso causa explosão de consultas em árvores profundas e risco de loop infinito caso exista ciclo nos dados.
> - **Propriedade nullable (`?Classe`) e verificação `!empty($this->..._id)`:** nós raiz possuem a FK `NULL`; sem essa checagem, o getter instanciaria um objeto vazio ou geraria erro no PHP 8.

```php
class Categoria extends TRecord
{
    const TABLENAME  = 'categoria';
    const PRIMARYKEY = 'id';
    const IDPOLICY   = 'serial'; // {max, serial, uuid, uuid7}

    const CREATEDBY  = 'created_by'; // Auditoria automática de usuário que incluiu o registro
    const CREATEDAT  = 'created_at'; // Auditoria automática de data e hora de inclusão do registro
    const UPDATEDBY  = 'updated_by'; // Auditoria automática de usuário que alterou o registro
    const UPDATEDAT  = 'updated_at'; // Auditoria automática de data e hora de alteração do registro
    const DELETEDBY  = 'deleted_by'; // Auditoria automática de usuário que excluiu o registro (softdelete)
    const DELETEDAT  = 'deleted_at'; // Auditoria automática de data e hora de exclusão do registro (softdelete)

    const CREATEDIN  = 'system_unit_id'; // Grava TSession::getValue('userunitid') no INSERT
    //const USERBYATT  = 'userid';       // 'userid' (padrão) | 'login' | 'usercustomcode'

    // Nullable porque o nó raiz tem categoria_pai_id = NULL
    private ?Categoria $categoria_pai = null;

    public function __construct($id = NULL, $callObjectLoad = TRUE)
    {
        parent::__construct($id, $callObjectLoad);
        parent::addAttribute('categoria_pai_id');
        parent::addAttribute('nome');
        parent::addAttribute('system_unit_id');
        parent::addAttribute('created_at');
        parent::addAttribute('updated_at');
        parent::addAttribute('deleted_at');
        parent::addAttribute('created_by');
        parent::addAttribute('updated_by');
        parent::addAttribute('deleted_by');
    }

    // Pai (N:1) — permite NULL (nó raiz) e bloqueia autorreferência direta
    public function set_categoria_pai(?Categoria $object)
    {
        if ($object && !empty($this->id) && $object->id == $this->id) {
            throw new Exception('Uma categoria não pode ser pai de si mesma.');
        }

        $this->categoria_pai    = $object;
        $this->categoria_pai_id = $object ? $object->id : null;
    }

    public function get_categoria_pai(): ?Categoria
    {
        if (empty($this->categoria_pai) && !empty($this->categoria_pai_id)) {
            $this->categoria_pai = new Categoria($this->categoria_pai_id);
        }

        return $this->categoria_pai;
    }

    // Filhos diretos (1:N Lazy)
    public function getSubcategorias(): array
    {
        return self::where('categoria_pai_id', '=', $this->id)
                   ->orderBy('nome')
                   ->load();
    }

    // Atalho para listar apenas nós raiz
    public static function getRaizes(): array
    {
        return self::where('categoria_pai_id', 'IS', NULL)
                   ->orderBy('nome')
                   ->load();
    }

    // Impede excluir um nó pai que ainda possui subcategorias
    public function delete($id = NULL)
    {
        $id = isset($id) ? $id : $this->id;
        parent::checkDependencies(self::class, 'categoria_pai_id', $id, 'Subcategoria');
        parent::delete($id);
    }
}
```

### Consultas Comuns em Autorrelacionamento

```php
// Listar nós raiz
$raizes = Categoria::getRaizes();

// Navegar para o pai (com null-safe operator PHP 8)
$nomePai = $categoria->categoria_pai?->nome ?? '(Raiz)';

// Listar filhos via método ou atalho nativo hasMany
$filhos = $categoria->getSubcategorias();
$filhos = $categoria->hasMany('Categoria', 'categoria_pai_id', 'id', 'nome');
```

---

## 10. Models sobre Views SQL (Cap. 4.10.3)

Para relatórios ou listagens que exigem múltiplos `JOIN`s, subqueries ou agregações complexas, o livro recomenda criar uma **View** no banco de dados e mapear uma classe `TRecord` somente leitura sobre ela — evitando espalhar SQL manual no código PHP:

```sql
CREATE VIEW view_sales AS
SELECT id, name, email, city_id, category_id,
       (SELECT SUM(total) FROM sale WHERE customer_id = customer.id) AS total,
       (SELECT MAX(date)  FROM sale WHERE customer_id = customer.id) AS last_date
  FROM customer;
```

```php
// app/model/ViewSales.php
class ViewSales extends TRecord
{
    const TABLENAME  = 'view_sales';
    const PRIMARYKEY = 'id';
    const IDPOLICY   = 'max';

    public function __construct($id = NULL, $callObjectLoad = TRUE)
    {
        parent::__construct($id, $callObjectLoad);
        parent::addAttribute('name');
        parent::addAttribute('email');
        parent::addAttribute('city_id');
        parent::addAttribute('category_id');
        parent::addAttribute('total');
        parent::addAttribute('last_date');
    }
}
```

> [!NOTE]
> Models sobre Views são **somente leitura**: não defina constantes de escrita/auditoria (`CREATEDAT`, `UPDATEDAT`, `DELETEDAT`, `CREATEDBY`, etc.) nem execute `store()`/`delete()`.

---

## 11. Log de Alterações por Model (`SystemChangeLogTrait` — Cap. 6.5.6)

No Template, o log de histórico de mudanças (`system_change_log` — valor antigo vs. valor novo por coluna) é habilitado individualmente em cada Model que exige auditoria detalhada:

```php
class SystemProgram extends TRecord
{
    const TABLENAME  = 'system_program';
    const PRIMARYKEY = 'id';
    const IDPOLICY   = 'max';

    use SystemChangeLogTrait;
}
```

> [!CAUTION]
> **Conflito com Hook Methods:** `SystemChangeLogTrait` implementa `onBeforeStore($object)`, `onAfterStore($object)` e `onAfterDelete($object)`. Se a Model também precisar implementar um desses hooks, use **alias de Trait** para não silenciar o log:
>
> ```php
> use SystemChangeLogTrait {
>     onBeforeStore as traitOnBeforeStore;
> }
>
> public function onBeforeStore($object)
> {
>     $this->traitOnBeforeStore($object); // preserva o registro de log
>     // sua regra customizada aqui
> }
> ```

---

## 12. Constantes Opcionais de `TRecord`: Cache (`CACHECONTROL`) e Sequence (`SEQUENCE`)

- **`const CACHECONTROL = 'TAPCache';`** *(ou outra classe que implemente `AdiantiCacheInterface`)*: habilita cache transparente de objetos carregados por chave primária (ideal para tabelas de domínio muito lidas e raramente alteradas; o `TRecord` atualiza/remove a chave no `store()` e `delete()`).
- **`const SEQUENCE = 'minha_tabela_seq';`**: define explicitamente o nome da sequence em bancos como PostgreSQL ou Oracle quando `IDPOLICY = 'serial'` e o nome difere do padrão `<tabela>_<pk>_seq` (ou `<tabela>_seq` no Oracle).

