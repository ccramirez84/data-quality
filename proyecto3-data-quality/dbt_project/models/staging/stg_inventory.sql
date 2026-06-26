select
    cast(inventory_id as integer) as inventory_id,
    cast(film_id as integer)      as film_id,
    cast(store_id as integer)     as store_id

from raw.inventory
