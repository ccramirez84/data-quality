-- Staging de pagos. 5 registros del dataset original tienen rental_id NULL
-- (pagos no asociados a una renta específica, p.ej. cargos administrativos).
-- Se conserva el NULL en vez de descartarlos o inventar un rental_id, para
-- no perder esos $7.95 USD de ingresos reales en los agregados de fct_rentals.

select
    cast(payment_id as integer)    as payment_id,
    cast(customer_id as integer)   as customer_id,
    cast(staff_id as integer)      as staff_id,
    cast(rental_id as integer)     as rental_id,
    cast(amount as decimal(10,2))  as amount,
    cast(payment_date as timestamp) as payment_date,
    rental_id is null               as is_unlinked_payment

from raw.payment
