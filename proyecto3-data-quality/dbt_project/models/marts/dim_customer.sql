select
    c.customer_id,
    c.first_name,
    c.last_name,
    c.first_name || ' ' || c.last_name as full_name,
    c.email,
    c.is_active,
    c.created_at,
    c.store_id,
    a.city,
    a.country

from {{ ref('stg_customer') }} c
left join {{ ref('stg_address') }} a
    on c.address_id = a.address_id
