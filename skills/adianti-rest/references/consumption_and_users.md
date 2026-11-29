# Exemplos de Consumo REST, RESTful, JWT e Usuários (`/users`)

Referência complementar da skill [adianti-rest](../SKILL.md) com exemplos prontos em **PHP**, **JavaScript (jQuery)** e **cURL (Shell)** para consumo de serviços REST/RESTful, autenticação Basic/JWT e gestão nativa de usuários e grupos no Adianti Template 8.

---

## 1. Formato Padrão de Resposta JSON

Todos os endpoints RESTful do Adianti retornam o envelope JSON abaixo:

```json
{
  "status": "success",
  "data": {
    "id": "1",
    "name": "Mary",
    "email": "mary@mary.com"
  }
}
```

Em caso de erro ou exceção (ex.: token expirado, chave inválida ou erro de validação):

```json
{
  "status": "error",
  "data": "Token expired. This operation is not allowed"
}
```

---

## 2. Consumo RESTful (PHP, JavaScript e cURL)

### 2.1. Carregar 1 Registro (`GET /recurso/<id>`)

```bash
# cURL (com Basic Auth)
curl -i -X GET -H "Authorization: Basic SUA_REST_KEY" \
  https://exemplo.com/sistema/contacts/1
```

```javascript
// JavaScript (jQuery)
$.ajax({
    type: 'GET',
    url: 'https://exemplo.com/sistema/contacts/1',
    headers: { 'Authorization': 'Basic SUA_REST_KEY' },
    success: function (response) {
        console.log(response.data);
    }
});
```

### 2.2. Listar com Filtros, Ordenação e Paginação (`GET /recurso`)

Os filtros seguem o formato de matriz `[["campo", "operador", "valor"], ...]` e aceitam `order`, `direction`, `limit` e `offset`.

```php
// PHP (usando helper request.php do Adianti Contacts API)
require_once 'request.php';

$body = [
    'order'     => 'name',
    'direction' => 'desc',
    'limit'     => 10,
    'offset'    => 0,
    'filters'   => [
        ['id', '>=', 1],
        ['id', '<=', 100],
    ],
];

$response = request('https://exemplo.com/sistema/contacts', 'GET', $body, 'Basic SUA_REST_KEY');
```

```bash
# cURL
curl -i -X GET \
  -H "Authorization: Basic SUA_REST_KEY" \
  -H "Content-Type: application/json" \
  -d '{"order":"name","direction":"desc","limit":10,"filters":[["id",">=",1]]}' \
  https://exemplo.com/sistema/contacts
```

### 2.3. Criar (`POST /recurso`) e Alterar (`PUT /recurso/<id>`)

```bash
# Criar registro (POST)
curl -i -X POST \
  -H "Authorization: Basic SUA_REST_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name":"Dino","email":"dino@email.com"}' \
  https://exemplo.com/sistema/contacts

# Alterar registro (PUT)
curl -i -X PUT \
  -H "Authorization: Basic SUA_REST_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name":"Dino Sauro"}' \
  https://exemplo.com/sistema/contacts/3
```

```javascript
// JavaScript (PUT com JSON)
$.ajax({
    type: 'PUT',
    contentType: 'application/json',
    url: 'https://exemplo.com/sistema/contacts/3',
    headers: { 'Authorization': 'Basic SUA_REST_KEY' },
    data: JSON.stringify({ name: 'Dino Sauro' }),
    dataType: 'json',
    success: function (response) {
        console.log(response.data);
    }
});
```

### 2.4. Excluir Registro Individual (`DELETE /recurso/<id>`) e em Lote (`DELETE /recurso`)

```bash
# Individual
curl -i -X DELETE \
  -H "Authorization: Basic SUA_REST_KEY" \
  https://exemplo.com/sistema/contacts/3

# Em lote com filtros
curl -i -X DELETE \
  -H "Authorization: Basic SUA_REST_KEY" \
  -H "Content-Type: application/json" \
  -d '{"filters":[["id",">",5],["id","<",10]]}' \
  https://exemplo.com/sistema/contacts
```

### 2.5. Chamar Método Personalizado (`GET /recurso/<id>/<metodo>`)

```bash
curl -i -X GET \
  -H "Authorization: Basic SUA_REST_KEY" \
  https://exemplo.com/sistema/contacts/1/name
```

---

## 3. Fluxo Completo de Autenticação JWT (Basic → Bearer)

> [!IMPORTANT]
> O token JWT obtido em `/auth/<user>/<senha>` possui validade padrão de **3 horas** (definida em `ApplicationAuthenticationRestService`). Ao enviar `Authorization: Bearer <token>`, o servidor cria temporariamente a sessão daquele usuário durante a requisição (`TSession::getValue('login')`, `userid`, etc.).

### PHP

```php
require_once 'request.php';

try {
    // 1. Solicita o Token JWT usando a chave global (rest_key)
    $token = request('https://exemplo.com/sistema/auth/admin/admin', 'GET', [], 'Basic SUA_REST_KEY');

    // 2. Consome o recurso RESTful autenticado como o usuário do token
    $response = request('https://exemplo.com/sistema/contacts/1', 'GET', [], 'Bearer ' . $token);
    print_r($response);
} catch (Exception $e) {
    echo 'Erro: ' . $e->getMessage();
}
```

### JavaScript (jQuery)

```javascript
$.ajax({
    type: 'GET',
    url: 'https://exemplo.com/sistema/auth/admin/admin',
    headers: { 'Authorization': 'Basic SUA_REST_KEY' },
    success: function (token) {
        $.ajax({
            type: 'GET',
            url: 'https://exemplo.com/sistema/contacts/1',
            headers: { 'Authorization': 'Bearer ' + token },
            success: function (response) {
                console.log('Dados:', response.data);
            }
        });
    }
});
```

### cURL (Shell)

```bash
# 1. Obter Token JWT
token=$(curl -s -H 'Authorization: Basic SUA_REST_KEY' https://exemplo.com/sistema/auth/admin/admin)

# 2. Consumir recurso com Bearer Token
curl -i -X GET \
  -H "Authorization: Bearer $token" \
  https://exemplo.com/sistema/contacts/1
```

---

## 4. Consumo REST Tradicional (`rest.php?class=...&method=...`)

Usado quando não há rotas amigáveis RESTful no `.htaccess`:

```php
require_once 'request.php';

$location = 'https://exemplo.com/sistema/rest.php';

// load (GET)
request($location, 'GET', ['class' => 'ContactRestService', 'method' => 'load', 'id' => 1], 'Basic SUA_REST_KEY');

// store - INSERT (sem id) ou UPDATE (com id)
request($location, 'POST', [
    'class'  => 'ContactRestService',
    'method' => 'store',
    'data'   => ['name' => 'Peter', 'email' => 'peter@email.com'],
], 'Basic SUA_REST_KEY');

// loadAll com filtros
request($location, 'GET', [
    'class'   => 'ContactRestService',
    'method'  => 'loadAll',
    'filters' => [['id', '>', 1]],
], 'Basic SUA_REST_KEY');

// countAll com filtros (nativo no AdiantiRecordService)
request($location, 'GET', [
    'class'   => 'ContactRestService',
    'method'  => 'countAll',
    'filters' => [['id', '>', 1]],
], 'Basic SUA_REST_KEY');

// delete / deleteAll
request($location, 'POST', ['class' => 'ContactRestService', 'method' => 'delete', 'id' => 3], 'Basic SUA_REST_KEY');
request($location, 'POST', ['class' => 'ContactRestService', 'method' => 'deleteAll', 'filters' => [['id', '>', 3]]], 'Basic SUA_REST_KEY');
```

---

## 5. Manipulação Nativa de Usuários e Grupos via REST (Template — Cap. 7.5)

O Adianti Template já traz rotas RESTful prontas no `htaccess-dist` para provisionamento externo de usuários (`/users`) e vínculo de grupos (`/user-groups`):

| Operação | Verbo + Endpoint | Payload / Parâmetros |
| :--- | :--- | :--- |
| **Listar usuários** | `GET /users` | `order`, `direction`, `filters` (ex.: `[['login', '=', 'pedro']]`) |
| **Consultar 1 usuário** | `GET /users/<id>` | — |
| **Criar usuário** | `POST /users` | `name`, `login`, `password`, `email`, `active` |
| **Vincular usuário a grupo** | `POST /user-groups` | `system_user_id`, `system_group_id` (ex.: `'2'` para Standard) |
| **Alterar usuário** | `PUT /users/<id>` | Campos a atualizar (ex.: `['name' => 'Novo Nome']`) |
| **Excluir usuário** | `DELETE /users/<id>` | — |

```php
require_once 'request.php';

$auth = 'Basic SUA_REST_KEY';
$base = 'https://exemplo.com/template';

// 1. Verifica se já existe usuário com login 'pedro'
$exists = request("{$base}/users", 'GET', ['filters' => [['login', '=', 'pedro']]], $auth);

if (!$exists) {
    // 2. Cria usuário
    $user = request("{$base}/users", 'POST', [
        'name'     => 'Pedro Paulo',
        'login'    => 'pedro',
        'password' => password_hash('senha_forte', PASSWORD_DEFAULT), // ou hash compatível com seu Template
        'email'    => 'pedro@teste.com',
        'active'   => 'Y',
    ], $auth);

    // 3. Vincula ao grupo 2 (Standard)
    request("{$base}/user-groups", 'POST', [
        'system_user_id'  => $user->id,
        'system_group_id' => '2',
    ], $auth);
}
```
