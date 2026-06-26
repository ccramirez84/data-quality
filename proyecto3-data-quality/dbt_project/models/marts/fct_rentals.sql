-- Tabla de hechos: una fila por renta, con su pago asociado (si existe) y
-- las llaves a las dimensiones de cliente, película y fecha.
--
-- Decisión de diseño: left join contra payment, no inner join. Una renta
-- puede no tener pago asociado todavía (proceso de facturación pendiente),
-- y un inner join la haría desaparecer silenciosamente del modelo. Se
-- prefiere mostrar amount_paid = NULL explícitamente.
--
-- payment_count y amount_paid se agregan con SUM/COUNT en lugar de un
-- join directo 1:1, porque en Sakila una renta puede, en teoría, tener
-- más de un pago asociado (ej. recargos por devolución tardía registrados
-- como pagos separados).

with payments_aggregated as (
    select
        rental_id,
        sum(amount)   as amount_paid,
        count(*)      as payment_count
    from {{ ref('stg_payment') }}
    where rental_id is not null
    group by rental_id
)

select
    r.rental_id,
    r.customer_id,
    inv.film_id,
    r.rental_date,
    r.return_date,
    cast(r.rental_date as date) as rental_date_day,
    r.is_returned,
    r.rental_duration_days,
    coalesce(p.amount_paid, 0)  as amount_paid,
    coalesce(p.payment_count, 0) as payment_count

from {{ ref('stg_rental') }} r
left join {{ ref('stg_inventory') }} inv
    on r.inventory_id = inv.inventory_id
left join payments_aggregated p
    on r.rental_id = p.rental_id
