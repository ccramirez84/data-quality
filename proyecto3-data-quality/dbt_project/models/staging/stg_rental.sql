-- Staging de rentas. return_date puede ser NULL: son rentas activas
-- (la película todavía no se ha devuelto). Se mantiene el NULL explícito
-- en vez de forzar una fecha ficticia, y se agrega una bandera is_returned
-- para que los modelos downstream no tengan que repetir esa lógica.

select
    cast(rental_id as integer)     as rental_id,
    cast(inventory_id as integer)  as inventory_id,
    cast(customer_id as integer)   as customer_id,
    cast(staff_id as integer)      as staff_id,
    cast(rental_date as timestamp) as rental_date,
    cast(return_date as timestamp) as return_date,
    return_date is not null        as is_returned,

    case
        when return_date is not null
        then date_diff('day', rental_date, return_date)
        else null
    end as rental_duration_days

from raw.rental
