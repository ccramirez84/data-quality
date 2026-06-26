-- Resuelve la cadena address -> city -> country en una sola vista, para
-- que dim_customer no tenga que hacer tres joins repetidos.

select
    a.address_id,
    trim(a.address)  as address_line,
    trim(a.district)  as district,
    trim(ci.city)      as city,
    trim(co.country)   as country

from raw.address a
inner join raw.city ci
    on a.city_id = ci.city_id
inner join raw.country co
    on ci.country_id = co.country_id
