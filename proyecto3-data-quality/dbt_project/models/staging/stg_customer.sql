-- Limpieza básica de la tabla fuente customer: cast de tipos y
-- normalización de nombres de columnas a snake_case consistente.

select
    cast(customer_id as integer)   as customer_id,
    cast(store_id as integer)      as store_id,
    cast(address_id as integer)    as address_id,
    trim(first_name)               as first_name,
    trim(last_name)                as last_name,
    lower(trim(email))             as email,
    cast(active as boolean)        as is_active,
    cast(create_date as date)      as created_at

from raw.customer
